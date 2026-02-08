from .views.get_grand_livre import get_grand_livre
from .views.get_comptes import get_comptes
from django.urls import path
urlpatterns = [
    path("get/", get_grand_livre, name="get_grand_livre"),
    path("comptes/get/", get_comptes, name="get_comptes"),
]