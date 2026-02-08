from django.urls import path
from .views.list_ecritures import ecritures_list
from .views.add_ecriture_lignes import add_ecriture_lignes_view
urlpatterns = [
    path("list_ecritures/", ecritures_list, name="list_ecritures"),
    path("add_ecriture_lignes/", add_ecriture_lignes_view, name="add_ecriture_lignes"),
]

