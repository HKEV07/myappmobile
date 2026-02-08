from django.urls import path
from Saisie_Comptable.Factures_Fournisseurs.views import (
    get_ecritures_comptables,
    rapprocher_facture
    )
urlpatterns = [
    path("get_ecritures_comptables/<int:facture_id>/", get_ecritures_comptables, name="get_ecritures_comptables"),
    path("rapprocher_facture/", rapprocher_facture, name="rapprocher_facture"),
]