"""
Configuration des routes API pour le module Cabinet
Fichier : cabinet/urls.py
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CabinetViewSet, 
    EntrepriseViewSet, 
    CollaborateurViewSet,
    DossierClientViewSet, 
    TVADeclarationViewSet, 
    HistoriqueDeclarationViewSet
)
from .views_prestations import (
    PrestationCabinetViewSet,
    PrestationEntrepriseViewSet
)
from .views_devis import (
    get_devis_for_cabinet,
    valider_devis,
    soumettre_reponse_devis,
    accepter_devis,
    refuser_devis
)

# Configuration du router REST Framework
router = DefaultRouter()

# Enregistrement des ViewSets
router.register(r'cabinets', CabinetViewSet, basename='cabinet')
router.register(r'entreprises', EntrepriseViewSet, basename='entreprise')
router.register(r'collaborateurs', CollaborateurViewSet, basename='collaborateur')
router.register(r'dossiers', DossierClientViewSet, basename='dossier')
router.register(r'tva-declarations', TVADeclarationViewSet, basename='tva-declaration')
router.register(r'historique-declarations', HistoriqueDeclarationViewSet, basename='historique')
router.register(r'prestations/cabinet', PrestationCabinetViewSet, basename='prestation-cabinet')
router.register(r'prestations/entreprise', PrestationEntrepriseViewSet, basename='prestation-entreprise')

# URLs patterns
urlpatterns = [
    path('', include(router.urls)),
    path('collaborateurs/check-email/', CollaborateurViewSet.as_view({'get': 'check_email'}), name='check-email'),
    path('devis-recus/', get_devis_for_cabinet, name='get-devis-recus'),
    path('devis/<int:devis_id>/valider/', valider_devis, name='valider-devis'),
    path('devis/<int:devis_id>/soumettre/', soumettre_reponse_devis, name='soumettre-devis'),
    path('devis/<int:devis_id>/accepter/', accepter_devis, name='accepter-devis'),
    path('devis/<int:devis_id>/refuser/', refuser_devis, name='refuser-devis'),
]
