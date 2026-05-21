from django.contrib import admin
from .models import Conversation, QuickResponse, EmergencyContact, UserSettings

@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('user', 'message_type', 'source_language', 'target_language', 'timestamp')
    list_filter = ('message_type', 'source_language', 'target_language')
    search_fields = ('message', 'translated_message', 'user__username')

@admin.register(QuickResponse)
class QuickResponseAdmin(admin.ModelAdmin):
    list_display = ('user', 'phrase', 'category', 'frequency_used', 'created_at')
    list_filter = ('category',)
    search_fields = ('phrase', 'user__username')

@admin.register(EmergencyContact)
class EmergencyContactAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'phone', 'contact_type', 'created_at')
    list_filter = ('contact_type',)
    search_fields = ('name', 'phone', 'user__username')

@admin.register(UserSettings)
class UserSettingsAdmin(admin.ModelAdmin):
    list_display = ('user', 'source_language', 'target_language', 'auto_speak', 'updated_at')
