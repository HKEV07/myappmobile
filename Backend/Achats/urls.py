from django.urls import path
from Achats.views import (
    delete_facture,
    download_pdf,
    get_achats,
    save_achats,
    extract_invoice,
    create_fournisseur,
    update_fournisseur,
    check_pdf_status_achats,
    update_achats
    
)


urlpatterns = [
    path('delete_facture/<path:file_url>/', delete_facture, name='delete_facture'),
    path('download_pdf/', download_pdf, name='download_pdf'),
    path('get_achats/', get_achats, name='get_achats'),
    path('pdf-status/<str:task_id>/', check_pdf_status_achats, name='check_pdf_status_achats'),  # ✅ Nouveau
    path('extract_invoice_achat/', extract_invoice, name='extract_invoice'),
    path('save_achats/', save_achats, name='save_achats'),
    path('create/Fournisseur_or_Clients/', create_fournisseur, name='create_fournisseur'),
    path('update/Fournisseur_or_Clients/<int:fournisseur_id>/', update_fournisseur, name='update_fournisseur'),
    path('update_achats/<int:facture_id>/', update_achats, name='update_achats'),
    
    
]
