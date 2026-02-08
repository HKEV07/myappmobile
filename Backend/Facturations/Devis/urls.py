from django.urls import path
 
from Facturations.Devis.views import (
    get_all_devis,
    create_devis,
    DeleteDevisAPIView,
    DownloadDevisPDFAPIView,
    EnvoyerDevisEmailAPIView,
    GenererFactureDepuisDevisAPIView,
    GetDevisForEditAPIView,
    UpdateDevisAPIView,
    UpdateDevisEncaisseAPIView,
    UpdateDevisStatutAPIView,
    LastDevisNumberAPIView,
    generate_devis_pdf_view,
    get_devis_pdf,
    get_devis_pdf_urls,
    check_pdf_status,
    check_email_status,
    get_next_devis_number
)
from Facturations.Devis.views.refresh_devis_pdf import RefreshDevisPDFAPIView
from Facturations.Devis.views.api_test_signal_endpoint import test_devis_signal
 
urlpatterns = [
    path('get_devis/', get_all_devis, name='get_devis'),
    path('create_devis/',create_devis,name='create_devis'),
    path("test-signal/", test_devis_signal, name="test_devis_signal"),  # 🧪 Test endpoint
    path("<int:devis_id>/download-pdf/", DownloadDevisPDFAPIView.as_view()),
    path("<int:devis_id>/refresh-pdf/", RefreshDevisPDFAPIView.as_view(), name="refresh_devis_pdf"),
    path("last-number/", LastDevisNumberAPIView.as_view()),
    path("next-number/", get_next_devis_number, name="get_next_devis_number"),
    path("<int:devis_id>/update_statut/",UpdateDevisStatutAPIView.as_view()),
    path("<int:devis_id>/update_encaisse/", UpdateDevisEncaisseAPIView.as_view()),
    path("<int:devis_id>/update/", UpdateDevisAPIView.as_view()),
    path("<int:devis_id>/edit/", GetDevisForEditAPIView.as_view()),
    path("<int:devis_id>/generer_facture/", GenererFactureDepuisDevisAPIView.as_view()),
    path("<int:devis_id>/envoyer-email/", EnvoyerDevisEmailAPIView.as_view()),  # ⭐ Asynchrone maintenant
    path("<int:devis_id>/email-status/", check_email_status, name='check_email_status'),  # ⭐ NOUVEAU
    path("delete/<int:devis_id>/", DeleteDevisAPIView.as_view()),
    path("generate_pdf/", generate_devis_pdf_view, name="generate_devis_pdf"),
    path("<int:devis_id>/generate-pdf/", generate_devis_pdf_view, name="generate_devis_pdf_with_id"),
    path("<int:devis_id>/get_pdf/", get_devis_pdf, name="get_facture_pdf"),
    path("get_pdf_urls/", get_devis_pdf_urls, name="get_devis_pdf_urls"),
    path('<int:devis_id>/pdf-status/', check_pdf_status, name='check_pdf_status'), 
 
 
 
 
   
 
 
   
]