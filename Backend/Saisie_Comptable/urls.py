from django.urls import path ,include
urlpatterns = [
    # path("Factures_Clients/", include("Saisie_Comptable.Factures_Clients.urls")),
    # path("Factures_Fournisseurs/", include("Saisie_Comptable.Factures_Fournisseurs.urls")),
    path("Saisie_Manuelle/", include("Saisie_Comptable.Saisie_Manuelle.urls")),
    path("Factures_Fournisseurs/", include("Saisie_Comptable.Factures_Fournisseurs.urls")),
    path("Factures_Clients/", include("Saisie_Comptable.Factures_Clients.urls")),

]
