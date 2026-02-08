from django.urls import path
from .views import (
    get_ecritures_comptables,
    update_ligne_ecriture,
    delete_ligne_ecriture,
    add_ligne_facture,
    api_get_lignes_factures,
    delete_ligne_facture,
    FactureDetailsAPIView,
    api_add_ligne_ecriture
    )
urlpatterns = [
    path("get_ecritures_comptables/<int:facture_id>/", get_ecritures_comptables, name="get_ecritures_comptables"),
    path("update_ligne_ecriture/<int:facture_id>/<int:ligne_id>/", update_ligne_ecriture, name="update_ligne_ecriture"),
    path("delete_ligne_ecriture/<int:ligne_id>/", delete_ligne_ecriture, name="delete_ligne_ecriture"),
    path("add_ligne_facture/<int:facture_id>/", add_ligne_facture, name="add_ligne_facture"),
    path("get_lignes_facture/<int:facture_id>/", api_get_lignes_factures, name="get_lignes_facture"),
    path("delete_ligne_facture/<int:ligne_id>/", delete_ligne_facture, name="delete_ligne_facture"),
    path("get_reglement_ecritures/<int:facture_id>/", FactureDetailsAPIView.as_view(), name="facture_details"),
    path("add_ecriture_lignes/<int:facture_id>/", api_add_ligne_ecriture, name="add_ecriture_lignes"),
]