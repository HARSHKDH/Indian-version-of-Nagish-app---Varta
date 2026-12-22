from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse, FileResponse
from django.utils import timezone
from django.db.models import Count, Q
import requests
from gtts import gTTS
import json
from io import BytesIO
from datetime import datetime, timedelta
from .models import Conversation, QuickResponse, EmergencyContact, UserSettings

# ============================
# AUTH VIEWS
# ============================

def home(request):
    if request.user.is_authenticated:
        return redirect('conversation')
    return redirect('auth')

def auth_page(request):
    if request.user.is_authenticated:
        return redirect('conversation')

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "signup":
            username = request.POST.get("username")
            email = request.POST.get("email")
            password = request.POST.get("password")
            confirm = request.POST.get("confirm")

            if password != confirm:
                messages.error(request, "Passwords do not match")
            elif User.objects.filter(username=username).exists():
                messages.error(request, "Username already exists")
            else:
                user = User.objects.create_user(username=username, email=email, password=password)
                login(request, user)
                return redirect("conversation")

        elif action == "signin":
            username = request.POST.get("username")
            password = request.POST.get("password")

            user = authenticate(request, username=username, password=password)
            if user is not None:
                login(request, user)
                return redirect("conversation")
            else:
                messages.error(request, "Invalid username or password")

    return render(request, "varta/auth.html")


# ============================
# MAIN CONVERSATION VIEW
# ============================

@login_required(login_url='auth')
def conversation_view(request):
    # Get or create user settings
    user_settings, _ = UserSettings.objects.get_or_create(user=request.user)
    
    # Get recent messages for initial load
    recent_messages = Conversation.objects.filter(user=request.user).order_by('-timestamp')[:100]
    
    # Today's stats
    today = timezone.now().date()
    today_messages = Conversation.objects.filter(
        user=request.user,
        timestamp__date=today
    ).count()

    # Prepare user data
    user_data = {
        "id": request.user.id,
        "name": request.user.get_full_name() or request.user.username,
        "email": request.user.email,
        "username": request.user.username,
        "settings": {
            "auto_speak": user_settings.auto_speak,
            "speech_rate": user_settings.speech_rate,
            "show_original": user_settings.show_original,
            "font_size": user_settings.font_size,
            "message_alerts": user_settings.message_alerts,
            "speech_alerts": user_settings.speech_alerts,
            "source_language": user_settings.source_language,
            "target_language": user_settings.target_language,
        }
    }

    messages_data = []
    for msg in reversed(list(recent_messages)):
        messages_data.append({
            "id": msg.id,
            "speaker": "You",
            "message": msg.message,
            "translated_message": msg.translated_message,
            "source_language": msg.source_language,
            "target_language": msg.target_language,
            "type": msg.message_type,
            "timestamp": msg.timestamp.isoformat()
        })

    # Quick responses from DB
    quick_responses_data = []
    for qr in QuickResponse.objects.filter(user=request.user):
        quick_responses_data.append({
            "id": qr.id,
            "text": qr.phrase,
            "category": qr.category,
            "language": qr.language,
            "frequency_used": qr.frequency_used,
        })

    # Emergency contacts from DB
    emergency_contacts_data = []
    for ec in EmergencyContact.objects.filter(user=request.user):
        emergency_contacts_data.append({
            "id": ec.id,
            "name": ec.name,
            "phone": ec.phone,
            "type": ec.contact_type,
        })

    return render(request, 'varta/conversation.html', {
        'user_data': user_data,
        'messages_data': messages_data,
        'quick_responses_data': quick_responses_data,
        'emergency_contacts_data': emergency_contacts_data,
        'today_messages': today_messages,
    })


def logout_view(request):
    logout(request)
    return redirect('auth')


# ============================
# TRANSLATION & TTS
# ============================

# MyMemory uses slightly different codes for some languages
MYMEMORY_CODE_MAP = {
    'jw': 'jv',      # Javanese
    'yue': 'zh-yue', # Cantonese
    'tl': 'tl',      # Filipino/Tagalog
    'mai': 'mai',    # Maithili
    'or': 'or',      # Odia
    'as': 'as',      # Assamese
    'sd': 'sd',      # Sindhi
    'ks': 'ks',      # Kashmiri
    'sa': 'sa',      # Sanskrit
}

def normalize_lang_for_mymemory(code):
    """Convert internal lang code to MyMemory-compatible code"""
    return MYMEMORY_CODE_MAP.get(code, code)

def detect_language(text):
    """Detect source language using MyMemory API"""
    try:
        url = f"https://api.mymemory.translated.net/get?q={requests.utils.quote(text[:100])}&langpair=|en"
        res = requests.get(url, timeout=5)
        detected = res.json().get("responseData", {}).get("detectedSourceLanguage", "en")
        return detected or "en"
    except:
        return "en"

@login_required(login_url='auth')
def translate_text(request):
    """Translate text between two languages"""
    text = request.GET.get("text", "").strip()
    target = request.GET.get("target", "en")
    source_override = request.GET.get("source", "").strip()  # explicit source lang from frontend
    
    if not text:
        return JsonResponse({"error": "No text provided"}, status=400)

    # Use explicit source if provided, otherwise auto-detect
    if source_override:
        source = source_override
    else:
        source = detect_language(text)

    # Normalize codes for MyMemory API
    source_mm = normalize_lang_for_mymemory(source)
    target_mm = normalize_lang_for_mymemory(target)

    # No external call is needed when both languages match.
    if source_mm.lower() == target_mm.lower():
        return JsonResponse({"source_lang": source, "translated_text": text})

    url = "https://api.mymemory.translated.net/get"
    try:
        res = requests.get(url, params={"q": text, "langpair": f"{source_mm}|{target_mm}"}, timeout=8)
        data = res.json()
        translated = data.get("responseData", {}).get("translatedText", "")
        provider_status = str(data.get("responseStatus", res.status_code))
        if provider_status == "429" or (isinstance(translated, str) and translated.upper().startswith("MYMEMORY WARNING")):
            return JsonResponse({"error": "Free translation quota reached; try again later.", "source_lang": source}, status=429)
        if res.status_code != 200 or provider_status != "200" or not isinstance(translated, str) or not translated.strip():
            return JsonResponse({"error": "Translation service unavailable; original message retained.", "source_lang": source}, status=502)
        return JsonResponse({"source_lang": source, "translated_text": translated})
    except (requests.RequestException, ValueError, TypeError, AttributeError):
        return JsonResponse({"error": "Translation service unavailable; original message retained.", "source_lang": source}, status=502)

@login_required(login_url='auth')
def text_to_speech(request):
    """Convert text into speech audio using gTTS"""
    text = request.GET.get("text", "").strip()
    lang = request.GET.get("lang", "en").strip()

    if not text:
        return JsonResponse({"error": "No text provided"}, status=400)

    # Normalize: gTTS uses short codes like 'en', 'hi', 'zh-CN'
    # Strip region if not needed (e.g. 'en-US' → 'en', but keep 'zh-CN')
    gtts_lang = lang
    if '-' in lang:
        base = lang.split('-')[0]
        # Languages that need the region code in gTTS
        region_needed = {'zh', 'pt'}
        if base not in region_needed:
            gtts_lang = base

    try:
        audio = BytesIO()
        gTTS(text=text, lang=gtts_lang, slow=False, timeout=10).write_to_fp(audio)
        audio.seek(0)
        if not audio.getbuffer().nbytes:
            raise ValueError("Empty audio")
        response = FileResponse(audio, content_type="audio/mpeg")
        response["Cache-Control"] = "no-store"
        return response
    except Exception:
        return JsonResponse({"error": "Speech provider unavailable; try browser speech."}, status=502)


# ============================
# CONVERSATION APIs
# ============================

@login_required(login_url='auth')
def save_conversation(request):
    """Save conversation message via AJAX"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            message = data.get('message')
            translated_message = data.get('translated_message', '')
            source_language = data.get('source_language', 'en')
            target_language = data.get('target_language', 'hi')
            message_type = data.get('type', 'text')
            
            if message:
                conversation = Conversation.objects.create(
                    user=request.user,
                    message=message,
                    translated_message=translated_message,
                    source_language=source_language,
                    target_language=target_language,
                    message_type=message_type
                )
                
                return JsonResponse({
                    "success": True,
                    "id": conversation.id,
                    "timestamp": conversation.timestamp.isoformat()
                })
            else:
                return JsonResponse({"success": False, "error": "No message provided"})
                
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    
    return JsonResponse({"success": False, "error": "Invalid method"})

@login_required(login_url='auth')
def get_conversation_history(request):
    """Get paginated conversation history for the current user"""
    page = int(request.GET.get('page', 1))
    per_page = int(request.GET.get('per_page', 50))
    search = request.GET.get('search', '').strip()
    filter_type = request.GET.get('filter', 'all')
    
    qs = Conversation.objects.filter(user=request.user)
    
    if search:
        qs = qs.filter(
            Q(message__icontains=search) | Q(translated_message__icontains=search)
        )
    
    if filter_type != 'all':
        qs = qs.filter(message_type=filter_type)
    
    total = qs.count()
    msgs = qs.order_by('-timestamp')[(page-1)*per_page : page*per_page]
    
    messages_data = [{
        "id": msg.id,
        "speaker": "You",
        "message": msg.message,
        "translated_message": msg.translated_message,
        "source_language": msg.source_language,
        "target_language": msg.target_language,
        "type": msg.message_type,
        "timestamp": msg.timestamp.isoformat()
    } for msg in msgs]
    
    return JsonResponse({"messages": messages_data, "total": total, "page": page})

@login_required(login_url='auth')
def clear_conversation_history(request):
    """Clear all conversation history for the current user"""
    if request.method == 'POST':
        Conversation.objects.filter(user=request.user).delete()
        return JsonResponse({"success": True})
    
    return JsonResponse({"success": False, "error": "Invalid method"})

@login_required(login_url='auth')
def delete_conversation_item(request, item_id):
    """Delete a single conversation item"""
    if request.method == 'POST':
        try:
            msg = Conversation.objects.get(id=item_id, user=request.user)
            msg.delete()
            return JsonResponse({"success": True})
        except Conversation.DoesNotExist:
            return JsonResponse({"success": False, "error": "Not found"}, status=404)
    return JsonResponse({"success": False, "error": "Invalid method"})

@login_required(login_url='auth')
def get_stats(request):
    """Get today's activity stats"""
    today = timezone.now().date()
    today_messages = Conversation.objects.filter(
        user=request.user,
        timestamp__date=today
    ).count()
    total_messages = Conversation.objects.filter(user=request.user).count()
    
    return JsonResponse({
        "today_messages": today_messages,
        "total_messages": total_messages,
    })


# ============================
# QUICK RESPONSES APIs
# ============================

@login_required(login_url='auth')
def list_quick_responses(request):
    """List all quick responses for the current user"""
    qrs = QuickResponse.objects.filter(user=request.user)
    data = [{
        "id": qr.id,
        "text": qr.phrase,
        "category": qr.category,
        "language": qr.language,
        "frequency_used": qr.frequency_used,
    } for qr in qrs]
    return JsonResponse({"quick_responses": data})

@login_required(login_url='auth')
def create_quick_response(request):
    """Create a new quick response"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            phrase = data.get('phrase', '').strip()
            category = data.get('category', 'General')
            language = data.get('language', 'en')
            
            if not phrase:
                return JsonResponse({"success": False, "error": "Phrase is required"})
            
            qr = QuickResponse.objects.create(
                user=request.user,
                phrase=phrase,
                category=category,
                language=language,
            )
            return JsonResponse({
                "success": True,
                "id": qr.id,
                "text": qr.phrase,
                "category": qr.category,
                "language": qr.language,
                "frequency_used": qr.frequency_used,
            })
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"success": False, "error": "Invalid method"})

@login_required(login_url='auth')
def delete_quick_response_api(request, response_id):
    """Delete a quick response"""
    if request.method == 'POST':
        try:
            qr = QuickResponse.objects.get(id=response_id, user=request.user)
            qr.delete()
            return JsonResponse({"success": True})
        except QuickResponse.DoesNotExist:
            return JsonResponse({"success": False, "error": "Not found"}, status=404)
    return JsonResponse({"success": False, "error": "Invalid method"})

@login_required(login_url='auth')
def increment_quick_response(request, response_id):
    """Increment frequency_used counter"""
    if request.method == 'POST':
        try:
            qr = QuickResponse.objects.get(id=response_id, user=request.user)
            qr.frequency_used += 1
            qr.save()
            return JsonResponse({"success": True, "frequency_used": qr.frequency_used})
        except QuickResponse.DoesNotExist:
            return JsonResponse({"success": False, "error": "Not found"}, status=404)
    return JsonResponse({"success": False, "error": "Invalid method"})


# ============================
# EMERGENCY CONTACTS APIs
# ============================

@login_required(login_url='auth')
def list_emergency_contacts(request):
    """List all emergency contacts for the current user"""
    contacts = EmergencyContact.objects.filter(user=request.user)
    data = [{
        "id": c.id,
        "name": c.name,
        "phone": c.phone,
        "type": c.contact_type,
    } for c in contacts]
    return JsonResponse({"contacts": data})

@login_required(login_url='auth')
def create_emergency_contact(request):
    """Create a new emergency contact"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            name = data.get('name', '').strip()
            phone = data.get('phone', '').strip()
            contact_type = data.get('type', 'Personal')
            
            if not name or not phone:
                return JsonResponse({"success": False, "error": "Name and phone are required"})
            
            contact = EmergencyContact.objects.create(
                user=request.user,
                name=name,
                phone=phone,
                contact_type=contact_type,
            )
            return JsonResponse({
                "success": True,
                "id": contact.id,
                "name": contact.name,
                "phone": contact.phone,
                "type": contact.contact_type,
            })
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"success": False, "error": "Invalid method"})

@login_required(login_url='auth')
def delete_emergency_contact(request, contact_id):
    """Delete an emergency contact"""
    if request.method == 'POST':
        try:
            contact = EmergencyContact.objects.get(id=contact_id, user=request.user)
            contact.delete()
            return JsonResponse({"success": True})
        except EmergencyContact.DoesNotExist:
            return JsonResponse({"success": False, "error": "Not found"}, status=404)
    return JsonResponse({"success": False, "error": "Invalid method"})


# ============================
# USER SETTINGS APIs
# ============================

@login_required(login_url='auth')
def get_settings(request):
    """Get user settings"""
    settings, _ = UserSettings.objects.get_or_create(user=request.user)
    return JsonResponse({
        "auto_speak": settings.auto_speak,
        "speech_rate": settings.speech_rate,
        "show_original": settings.show_original,
        "font_size": settings.font_size,
        "message_alerts": settings.message_alerts,
        "speech_alerts": settings.speech_alerts,
        "source_language": settings.source_language,
        "target_language": settings.target_language,
    })

@login_required(login_url='auth')
def update_settings(request):
    """Update user settings"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            settings, _ = UserSettings.objects.get_or_create(user=request.user)
            
            if 'auto_speak' in data:
                settings.auto_speak = bool(data['auto_speak'])
            if 'speech_rate' in data:
                settings.speech_rate = float(data['speech_rate'])
            if 'show_original' in data:
                settings.show_original = bool(data['show_original'])
            if 'font_size' in data:
                settings.font_size = data['font_size']
            if 'message_alerts' in data:
                settings.message_alerts = bool(data['message_alerts'])
            if 'speech_alerts' in data:
                settings.speech_alerts = bool(data['speech_alerts'])
            if 'source_language' in data:
                settings.source_language = data['source_language']
            if 'target_language' in data:
                settings.target_language = data['target_language']
            
            settings.save()
            return JsonResponse({"success": True})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"success": False, "error": "Invalid method"})

@login_required(login_url='auth')
def update_profile(request):
    """Update user profile (name/email)"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            first_name = data.get('first_name', '').strip()
            last_name = data.get('last_name', '').strip()
            email = data.get('email', '').strip()
            
            user = request.user
            if first_name:
                user.first_name = first_name
            if last_name is not None:
                user.last_name = last_name
            if email:
                user.email = email
            user.save()
            
            return JsonResponse({
                "success": True,
                "name": user.get_full_name() or user.username,
                "email": user.email,
            })
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})
    return JsonResponse({"success": False, "error": "Invalid method"})