from django.urls import path 
from .views.get_factures import get_factures
from .views.get_facture_pdf import get_facture_pdf
from .views.get_facture_pdf_urls import get_facture_pdf_urls
from .views.create_facture import create_facture
from .views.get_facture_by_id import get_facture_by_id
from .views.update_facture import update_facture
from .views.download_facture import download_facture_pdf
from .views.delete_facture import delete_facture
from .views.update_facture_statut import update_facture_statut
from .views.envoyer_facture import envoyer_facture_email
from .views.get_last_facture_number import get_last_facture_number
from .views.get_paiements_by_facture_numero import get_paiements_by_facture_numero
from .views.generate_facture_pdf import generate_facture_pdf
from .views.get_next_invoice_number import get_next_invoice_number
# Importez depuis les bons fichiers
from .views.check_pdf_status import check_pdf_status, get_facture_pdf_url
from .views.pdf_status import get_pdf_status
from .views.check_email_status import check_facture_email_status
# Note: create_facture est déjà importé plus haut

urlpatterns = [
    path('get_factures/', get_factures, name='get_factures'),
    path('<int:facture_id>/pdf/', get_facture_pdf, name='get_factures_pdf'),
    path('pdf_urls/', get_facture_pdf_urls, name='get_pdf_urls'),
    path('create/', create_facture, name='create_facture'),
    path("get_factures_by_id/<int:facture_id>/", get_facture_by_id, name="get_facture_by_id"), 
    path('<int:facture_id>/update/', update_facture, name='update_facture'),
    path('<int:facture_id>/download/', download_facture_pdf, name='download_facture_pdf'),
    path('<int:facture_id>/delete/', delete_facture, name='delete_facture'),
    path('<int:facture_id>/update_statut/', update_facture_statut, name='update_facture_statut'),
    path('<int:facture_id>/envoyer_email/', envoyer_facture_email, name='envoyer_email'),
    path('<int:facture_id>/email-status/', check_facture_email_status, name='check_facture_email_status'),
    path('last_number/', get_last_facture_number, name='get_last_facture_number'),
    path('next_number/', get_next_invoice_number, name='get_next_invoice_number'),
    path('get_by_numero/<str:numero_facture>/', get_paiements_by_facture_numero, name='get_paiements_facture'),    
    path('generate_pdf/', generate_facture_pdf, name='generate_facture_pdf'),    
    # Corrigez ces paths - utilisez les fonctions importées correctement
    path('create_facture/', create_facture, name='create_facture_async'),  # Utilise la fonction importée
    path('pdf-status/<str:task_id>/', check_pdf_status, name='check_pdf_status'),
    path('<int:facture_id>/pdf-url/', get_facture_pdf_url, name='get_facture_pdf_url'),
    path('pdf-status/<str:task_id>/', get_pdf_status, name='pdf-status'),
]