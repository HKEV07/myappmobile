from django.urls import path
from Ventes.views import get_ventes , extract_invoice_vente , save_ventes
from Ventes.views.check_pdf_status import check_pdf_status
from Ventes.views.generate_sas_url import GenerateSasUrlAPIView


urlpatterns = [
    path('get_ventes/', get_ventes, name='get_ventes'),
    path('extract_invoice_vente/', extract_invoice_vente, name='extract_invoice_vente'),
    path('save_ventes/', save_ventes, name='save_ventes'),
    path('pdf-status/<str:task_id>/', check_pdf_status, name='check_pdf_status'),
    path('generate_sas_url/', GenerateSasUrlAPIView.as_view(), name='generate_sas_url'),
]