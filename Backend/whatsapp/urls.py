from django.urls import path
from .views import (
    SendWhatsappPDFView,
    SendWhatsappQuotePDFView,
    WhatsappTaskStatusView,
    whatsapp_webhook
)

urlpatterns = [
    # Envoi de facture via WhatsApp (asynchrone)
    path('send-whatsapp-pdf/', SendWhatsappPDFView.as_view(), name='send-whatsapp-pdf'),
    
    # Envoi de devis via WhatsApp (asynchrone)
    path('send-quote-pdf/', SendWhatsappQuotePDFView.as_view(), name='send-whatsapp-quote'),
    
    # Vérifier le statut d'une tâche d'envoi WhatsApp
    path('status/<str:task_id>/', WhatsappTaskStatusView.as_view(), name='whatsapp-task-status'),
    
    # Webhook pour recevoir les messages WhatsApp
    path('webhook/', whatsapp_webhook, name='whatsapp-webhook'),
]