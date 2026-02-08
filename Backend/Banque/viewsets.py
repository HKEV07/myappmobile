from rest_framework import viewsets
from rest_framework.permissions import AllowAny, IsAuthenticated
from core.models.models_tables import ComptesBancaires
from .serializers import ComptesBancairesSerializer
import os


class ComptesBancairesViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet pour récupérer les comptes bancaires d'une entreprise.
    
    Filtrage par entreprise_id:
    /api/banque/comptes/?entreprise_id=1
    """
    serializer_class = ComptesBancairesSerializer
    
    # En développement, permettre l'accès sans authentification
    # En production, utiliser IsAuthenticated
    permission_classes = [AllowAny] if os.getenv('DEBUG', 'True').lower() == 'true' else [IsAuthenticated]

    def get_queryset(self):
        """Filtre les comptes bancaires par entreprise_id"""
        queryset = ComptesBancaires.objects.all()
        
        entreprise_id = self.request.query_params.get('entreprise_id')
        if entreprise_id:
            queryset = queryset.filter(entreprise_id=entreprise_id)
            print(f"🔍 Filtre appliqué: entreprise_id={entreprise_id}, résultats: {queryset.count()}")
        else:
            print(f"⚠️ Pas de filtre entreprise_id fourni")
        
        return queryset
