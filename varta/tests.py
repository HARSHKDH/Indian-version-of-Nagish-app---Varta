from io import BytesIO
from unittest.mock import patch
from django.contrib.auth.models import User
from django.test import Client, TestCase
from .models import Conversation

class VartaTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="tester", password="local-test-password")

    def test_guest_redirected(self):
        self.assertEqual(self.client.get("/conversation/").status_code, 302)

    def test_sign_up_and_history(self):
        response = self.client.post("/auth/", {"action": "signup", "username": "newuser", "email": "test@example.invalid", "password": "new-local-password", "confirm": "new-local-password"})
        self.assertRedirects(response, "/conversation/")
        response = self.client.post("/api/conversation/save/", {"message": "नमस्ते"}, content_type="application/json")
        self.assertTrue(response.json()["success"])
        self.assertEqual(self.client.get("/api/conversation/history/").json()["messages"][0]["message"], "नमस्ते")

    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post("/api/conversation/clear/").status_code, 403)

    def test_history_isolation_and_safe_json(self):
        self.client.force_login(self.user)
        Conversation.objects.create(user=self.user, message="</script><script>alert(1)</script>")
        other = User.objects.create_user(username="other")
        Conversation.objects.create(user=other, message="private")
        response = self.client.get("/conversation/")
        self.assertContains(response, r"\u003C/script\u003E")
        self.assertNotContains(response, "</script><script>alert(1)</script>")
        self.assertNotContains(self.client.get("/api/conversation/history/"), '"private"')

    @patch("varta.views.gTTS")
    def test_speech_emits_nonempty_audio(self, tts):
        tts.return_value.write_to_fp.side_effect = lambda fp: fp.write(b"test audio")
        self.client.force_login(self.user)
        response = self.client.get("/text-to-speech/", {"text": "hello"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), b"test audio")

    @patch("varta.views.gTTS")
    def test_speech_provider_failure(self, tts):
        tts.side_effect = RuntimeError("provider unavailable")
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/text-to-speech/", {"text": "hello"}).status_code, 502)


    def test_production_asgi_import(self):
        from Nagish.asgi import application
        self.assertIn("http", application.application_mapping)
        self.assertIn("websocket", application.application_mapping)


    @patch("varta.views.requests.get")
    def test_translation_quota_not_saved_as_translation(self, get):
        self.client.force_login(self.user)
        get.return_value.status_code = 200
        get.return_value.json.return_value = {"responseStatus": 429, "responseData": {"translatedText": "MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS"}}
        response = self.client.get("/translate-text/", {"text":"Hello", "source":"en", "target":"hi"})
        self.assertEqual(response.status_code, 429)
        self.assertNotIn("translated_text", response.json())

    @patch("varta.views.requests.get")
    def test_translation_success_and_same_language(self, get):
        self.client.force_login(self.user)
        get.return_value.status_code = 200
        get.return_value.json.return_value = {"responseStatus": 200, "responseData": {"translatedText": "नमस्ते"}}
        response = self.client.get("/translate-text/", {"text":"Hello", "source":"en", "target":"hi"})
        self.assertEqual(response.json()["translated_text"], "नमस्ते")
        get.reset_mock()
        response = self.client.get("/translate-text/", {"text":"Hello", "source":"en", "target":"en"})
        self.assertEqual(response.json()["translated_text"], "Hello")
        get.assert_not_called()
