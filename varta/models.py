from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class Conversation(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    translated_message = models.TextField(blank=True)
    source_language = models.CharField(max_length=10, default='en')
    target_language = models.CharField(max_length=10, default='hi')
    message_type = models.CharField(max_length=20, choices=[
        ('text', 'Text'),
        ('speech', 'Speech'),
        ('quick_response', 'Quick Response')
    ], default='text')
    timestamp = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['-timestamp']
    
    def __str__(self):
        return f"{self.user.username}: {self.message[:50]}"

class QuickResponse(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    phrase = models.TextField()
    language = models.CharField(max_length=10, default='en')
    category = models.CharField(max_length=50, default='General')
    frequency_used = models.IntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['-frequency_used', '-created_at']
    
    def __str__(self):
        return f"{self.user.username}: {self.phrase[:50]}"

class EmergencyContact(models.Model):
    CONTACT_TYPES = [
        ('Emergency Services', 'Emergency Services'),
        ('Medical', 'Medical'),
        ('Police', 'Police'),
        ('Fire Department', 'Fire Department'),
        ('Personal', 'Personal'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=30)
    contact_type = models.CharField(max_length=30, choices=CONTACT_TYPES, default='Personal')
    created_at = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['contact_type', 'name']
    
    def __str__(self):
        return f"{self.user.username}: {self.name} ({self.phone})"

class UserSettings(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='varta_settings')
    auto_speak = models.BooleanField(default=True)
    speech_rate = models.FloatField(default=1.0)
    show_original = models.BooleanField(default=True)
    font_size = models.CharField(max_length=20, default='text-base')
    message_alerts = models.BooleanField(default=True)
    speech_alerts = models.BooleanField(default=True)
    source_language = models.CharField(max_length=10, default='en')
    target_language = models.CharField(max_length=10, default='hi')
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"{self.user.username} settings"