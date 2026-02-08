from django.urls import path
from Relives_bancaires.views import (
    get_releves, 
    extract_bank_statement,
    extract_bank_statement_async,
    check_releve_import_status,
    get_releve_with_mouvements,
    enregistrer_releve, 
    supprimer_releve,
    check_deletion_status,
    get_last_releves,
    GenerateSasUrlAPIView,
    check_releve_pdf_status,
    afficher_mouvements
)

urlpatterns = [
    path('get_relives/', get_releves, name='get_relives'),
    path('extract_bank_statement/', extract_bank_statement, name='extract_bank_statement'),
    path('extract_bank_statement_async/', extract_bank_statement_async, name='extract_bank_statement_async'),
    path('check_releve_import_status/', check_releve_import_status, name='check_releve_import_status'),
    path('get_releve_with_mouvements/', get_releve_with_mouvements, name='get_releve_with_mouvements'),
    path('enregistrer_releve/', enregistrer_releve, name='enregistrer_releve'),
    path('supprimer_releve/<int:releve_id>/', supprimer_releve, name='supprimer_releve'),
    path('check_deletion_status/<int:releve_id>/', check_deletion_status, name='check_deletion_status'),
    path('get_last_releves/', get_last_releves, name='get_last_releves'),
    path('generate_sas_url/', GenerateSasUrlAPIView.as_view(), name='generate_sas_url'), 
    path(
        'check_releve_pdf_status/<str:pdf_filename>/',
        check_releve_pdf_status,
        name='check_releve_pdf_status'
    ),
    path('afficher_mouvements/', afficher_mouvements, name='afficher_mouvements'),
]
