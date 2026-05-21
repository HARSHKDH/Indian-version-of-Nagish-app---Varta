from django.urls import path
from . import views

urlpatterns = [
    # Page routes
    path('', views.home, name='home'),
    path('auth/', views.auth_page, name='auth'),
    path('conversation/', views.conversation_view, name='conversation'),
    path('logout/', views.logout_view, name='logout'),

    # Translation & TTS
    path('translate-text/', views.translate_text, name='translate_text'),
    path('text-to-speech/', views.text_to_speech, name='text_to_speech'),

    # Conversation APIs
    path('api/conversation/save/', views.save_conversation, name='save_conversation'),
    path('api/conversation/history/', views.get_conversation_history, name='get_conversation_history'),
    path('api/conversation/clear/', views.clear_conversation_history, name='clear_conversation_history'),
    path('api/conversation/delete/<int:item_id>/', views.delete_conversation_item, name='delete_conversation_item'),
    path('api/stats/', views.get_stats, name='get_stats'),

    # Quick Responses APIs
    path('api/quick-responses/', views.list_quick_responses, name='list_quick_responses'),
    path('api/quick-responses/create/', views.create_quick_response, name='create_quick_response'),
    path('api/quick-responses/delete/<int:response_id>/', views.delete_quick_response_api, name='delete_quick_response_api'),
    path('api/quick-responses/increment/<int:response_id>/', views.increment_quick_response, name='increment_quick_response'),

    # Emergency Contacts APIs
    path('api/emergency-contacts/', views.list_emergency_contacts, name='list_emergency_contacts'),
    path('api/emergency-contacts/create/', views.create_emergency_contact, name='create_emergency_contact'),
    path('api/emergency-contacts/delete/<int:contact_id>/', views.delete_emergency_contact, name='delete_emergency_contact'),

    # Settings APIs
    path('api/settings/', views.get_settings, name='get_settings'),
    path('api/settings/update/', views.update_settings, name='update_settings'),
    path('api/profile/update/', views.update_profile, name='update_profile'),
]