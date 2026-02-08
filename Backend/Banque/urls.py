from django.urls import path, include
from rest_framework.routers import DefaultRouter
from Banque.viewsets import ComptesBancairesViewSet
from Banque.views import (
    afficher_mouvements,
    assignedafacturebanque,
    assigneda_comment_banque,
    chercher_factures,
    extract_invoice_banque,
    rapprocher_facture,
    rejeter_facture,
    saveafacturebanque,
    update_status_non_categorise,
    valider_ligne,
    get_bank_stats,
    update_ecriture_compte_tiers,
    get_facture_by_numero,
    reconciliate_mouvement
    )
from Banque.views.get_factures_liees import get_factures_liees, rejeter_facture_banque

# Router pour les ViewSets
router = DefaultRouter()
router.register(r'comptes', ComptesBancairesViewSet, basename='comptes-bancaires')

urlpatterns = [
    # API REST endpoints
    path('', include(router.urls)),
    
    # Anciens endpoints
    path('afficher_mouvements/', afficher_mouvements, name='afficher_mouvements'),
    path('assigne_facture_banque/', assignedafacturebanque, name='assignedafacturebanque'),
    path('assigne_comment_banque/', assigneda_comment_banque, name='assigneda_comment_banque'),
    path('chercher_factures/', chercher_factures, name='chercher_factures'),
    path('extract_invoice_banque/', extract_invoice_banque, name='extract_invoice_banque'),
    path('rapprocher_facture/', rapprocher_facture, name='rapprocher_facture'),
    path('rejeter_facture/', rejeter_facture, name='rejeter_facture'),
    path('save_facture_banque/', saveafacturebanque, name='save'),
    path('update_status_non_categorise/', update_status_non_categorise, name='update_status_non_categorise'),
    path('valider_ligne/', valider_ligne, name='valider_ligne'),
    path('get_bank_stats/', get_bank_stats, name='get_bank_stats'),
    path('update_ecriture_compte_tiers/', update_ecriture_compte_tiers, name='update_ecriture_compte_tiers'),
    path('get_facture_by_numero/', get_facture_by_numero, name='get_facture_by_numero'),
    path('get_factures_liees/', get_factures_liees, name='get_factures_liees'),
    path('rejeter_facture_banque/', rejeter_facture_banque, name='rejeter_facture_banque'),
    path('reconciliate_mouvement/', reconciliate_mouvement, name='reconciliate_mouvement'),
]
