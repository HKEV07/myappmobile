"""
Views API pour la gestion des prestations Cabinet et Entreprise
"""
from urllib import request
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db.models import Prefetch

from .models import Cabinet
from .models_prestations import PrestationCabinet, PrestationEntreprise
from .serializers_prestations import (
    PrestationCabinetSerializer,
    PrestationEntrepriseSerializer,
    PrestationsMixteSerializer
)
from Entreprises.models import Entreprises


class PrestationCabinetViewSet(viewsets.ModelViewSet):
    """
    API pour gérer les prestations du cabinet
    Permissions: Seulement les admins du cabinet
    """
    serializer_class = PrestationCabinetSerializer
    permission_classes = [IsAuthenticated]
    
 
    def get_queryset(self):
        """Retourner les prestations du cabinet de l'utilisateur"""
        from Utilisateurs.models import Users
        
        user_email = self.request.user.email
        users_record = Users.objects.filter(email=user_email).first()
        
        # Si l'utilisateur a un cabinet, retourner ses prestations
        if users_record and users_record.cabinet_id:
            return PrestationCabinet.objects.filter(
                cabinet_id=users_record.cabinet_id,
                actif=True
            ).order_by('ordre', 'nom')
        return PrestationCabinet.objects.none()

    def create(self, request, *args, **kwargs):
        """Créer une prestation pour le cabinet de l'utilisateur"""
        from Utilisateurs.models import Users
        
        user_email = request.user.email
        users_record = Users.objects.filter(email=user_email).first()
        
        # Vérifier que l'utilisateur est admin du cabinet
        if not users_record or users_record.role != 'admin':
            return Response(
                {'error': 'Vous n\'avez pas la permission de créer des prestations'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        cabinet_id = users_record.cabinet_id
        if not cabinet_id:
            return Response(
                {'error': 'Vous n\'êtes associé à aucun cabinet'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Ajouter le cabinet_id
        serializer.save(cabinet_id=cabinet_id)
        
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'], url_path='by-cabinet/(?P<cabinet_id>[^/.]+)')
    def by_cabinet(self, request, cabinet_id=None):
        """Récupérer les prestations d'un cabinet spécifique"""
        prestations = PrestationCabinet.objects.filter(
            cabinet_id=cabinet_id,
            actif=True
        ).order_by('ordre', 'nom')
        
        serializer = self.get_serializer(prestations, many=True)
        return Response(serializer.data)


class PrestationEntrepriseViewSet(viewsets.ModelViewSet):
    def get_object(self):
        """
        Récupérer l'objet par ID sans filtrer par entreprise_id (pour retrieve/update/destroy)
        """
        lookup_url_kwarg = self.lookup_url_kwarg or self.lookup_field
        lookup_value = self.kwargs.get(lookup_url_kwarg)
        print(f"[DEBUG] get_object: lookup_field={self.lookup_field}, lookup_value={lookup_value}")
        obj = PrestationEntreprise.objects.get(pk=lookup_value)
        self.check_object_permissions(self.request, obj)
        return obj
    """
    API pour gérer les prestations spécifiques de l'entreprise
    Affiche aussi les prestations du cabinet
    """
    serializer_class = PrestationEntrepriseSerializer
    permission_classes = [IsAuthenticated]
    

    def get_queryset(self):
        """
        Par défaut, ne retourne que les prestations custom de l'entreprise (comportement DRF standard).
        La méthode list est surchargée pour retourner cabinet + entreprise.
        """
        entreprise_id = self.request.query_params.get('entreprise_id')
        if entreprise_id:
            return PrestationEntreprise.objects.filter(
                entreprise_id=entreprise_id,
                actif=True
            ).order_by('-date_modification')
        return PrestationEntreprise.objects.none()

    def list(self, request, *args, **kwargs):
        """
        Retourner les prestations custom de l'entreprise ET les prestations du cabinet associé
        """
        entreprise_id = request.query_params.get('entreprise_id')
        if not entreprise_id:
            return Response(
                {'error': 'Paramètre entreprise_id requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response(
                {'error': 'Entreprise non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )
        # Prestations du cabinet
        prestations_cabinet = PrestationCabinet.objects.filter(
            cabinet=entreprise.cabinet,
            actif=True
        ).order_by('ordre', 'nom')
        # Prestations custom de l'entreprise
        prestations_custom = PrestationEntreprise.objects.filter(
            entreprise=entreprise,
            actif=True
        ).order_by('-date_modification')
        data = {
            'prestations_cabinet': PrestationCabinetSerializer(prestations_cabinet, many=True).data,
            'prestations_custom': PrestationEntrepriseSerializer(prestations_custom, many=True).data
        }
        return Response(data)
    
    @action(detail=False, methods=['get'], url_path='mixtes')
    def prestations_mixtes(self, request):
        """
        Retourner les prestations mixtes pour une entreprise
        = Prestations du cabinet + Prestations custom
        """
        entreprise_id = request.query_params.get('entreprise_id')
        print(f"[DEBUG] prestations_mixtes: entreprise_id={entreprise_id}")
        
        if not entreprise_id:
            return Response(
                {'error': 'Paramètre entreprise_id requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response(
                {'error': 'Entreprise non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Prestations du cabinet
        print("[DEBUG] Récupération des prestations du cabinet",entreprise)
        prestations_cabinet = PrestationCabinet.objects.filter(
            cabinet=entreprise.cabinet,
            actif=True
        ).order_by('ordre', 'nom')
        print(f"[DEBUG] Prestations du cabinet trouvées: {prestations_cabinet}")
        
        # Prestations custom
        prestations_custom = PrestationEntreprise.objects.filter(
            entreprise=entreprise,
            actif=True
        ).order_by('-date_modification')
        print(f"[DEBUG] Prestations custom trouvées: {prestations_custom}")
        data = {
            'prestations_cabinet': PrestationCabinetSerializer(
                prestations_cabinet,
                many=True
            ).data,
            'prestations_custom': PrestationEntrepriseSerializer(
                prestations_custom,
                many=True
            ).data
        }
        
        return Response(data)
    
    def create(self, request, *args, **kwargs):
        """Créer une prestation custom pour l'entreprise"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(est_custom=True)
        
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        """
        Mettre à jour une prestation custom (PUT)
        Paramètres requis: user_email, user_role
        """
        print("[DEBUG] Appel API update PrestationEntrepriseViewSet")
        print(f"[DEBUG] Données reçues: {request.data}")
        # Récupérer les paramètres utilisateur
        user_email = request.query_params.get('user_email')
        user_role = request.query_params.get('user_role')
        print(f"[DEBUG] user_email: {user_email}, user_role: {user_role}")
        if not user_email or not user_role:
            print("[DEBUG] Paramètres user_email et user_role manquants")
            return Response(
                {'error': 'Paramètres user_email et user_role requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        # Récupérer l'instance
        try:
            instance = self.get_object()
            print(f"[DEBUG] Instance trouvée: {instance}")
        except PrestationEntreprise.DoesNotExist:
            print("[DEBUG] PrestationEntreprise non trouvée")
            return Response(
                {'error': 'Prestation non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )
        # ...permissions et accès entreprise (optionnel)...
        partial = kwargs.pop('partial', False)
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        print(f"[DEBUG] Serializer valid: {serializer.is_valid()}")
        serializer.is_valid(raise_exception=True)
        serializer.save()
        print(f"[DEBUG] Prestation mise à jour: {serializer.data}")
        return Response(serializer.data)
    
    def partial_update(self, request, *args, **kwargs):
        """
        Mise à jour partielle (PATCH)
        Paramètres requis: user_email, user_role
        """
        kwargs['partial'] = True
        return self.update(request, *args, **kwargs)
    
    def destroy(self, request, *args, **kwargs):
        """
        Supprimer une prestation custom (soft delete)
        Paramètres requis: user_email, user_role
        """
        print("[DEBUG] Appel API destroy PrestationEntrepriseViewSet")
        # Récupérer les paramètres utilisateur
        user_email = request.query_params.get('user_email')
        user_role = request.query_params.get('user_role')
        print(f"[DEBUG] user_email: {user_email}, user_role: {user_role}")
        if not user_email or not user_role:
            print("[DEBUG] Paramètres user_email et user_role manquants")
            return Response(
                {'error': 'Paramètres user_email et user_role requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        # Récupérer l'instance
        try:
            instance = self.get_object()
            print(f"[DEBUG] Instance trouvée: {instance}")
        except PrestationEntreprise.DoesNotExist:
            print("[DEBUG] PrestationEntreprise non trouvée")
            return Response(
                {'error': 'Prestation non trouvée'},
                status=status.HTTP_404_NOT_FOUND
            )
        # ...permissions et accès entreprise (optionnel)...
        # Soft delete: marquer comme inactif au lieu de supprimer
        instance.actif = False
        instance.save()
        print(f"[DEBUG] Prestation désactivée (soft delete): {instance.id}")
        return Response(
            {'message': 'Prestation désactivée avec succès'},
            status=status.HTTP_204_NO_CONTENT
        )