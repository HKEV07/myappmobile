"""
URLs pour les API de prestations Cabinet et Entreprise
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views_prestations import PrestationCabinetViewSet, PrestationEntrepriseViewSet

router = DefaultRouter()
router.register(r'cabinet', PrestationCabinetViewSet, basename='prestation-cabinet')
router.register(r'entreprise', PrestationEntrepriseViewSet, basename='prestation-entreprise')

urlpatterns = [
    path('', include(router.urls)),
]
