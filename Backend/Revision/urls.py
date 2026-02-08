from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import configuration_views
from .views import RapprochementBancaireViewSet

# Router pour les ViewSets
router = DefaultRouter()
router.register(r'rapprochement', RapprochementBancaireViewSet, basename='rapprochement-bancaire')

urlpatterns = [
    path("journaux/", include("Revision.Journaux.urls")),
    path("balance/", include("Revision.Balance.urls")),
    path("grand_livre/", include("Revision.Grand_Livre.urls")),
    path("configuration/comptes-attente/", configuration_views.comptes_attente, name="comptes_attente"),
    # API endpoints
    path('', include(router.urls)),
]
