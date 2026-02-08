"""
Vues Django REST Framework avec filtrage par rôle utilisateur
Gestion des rôles: admin, collab, lecture
"""
from urllib import request
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db.models import Q
from datetime import date

from .models import Cabinet, DossierClient
from Entreprises.models.Entreprises import Entreprises as Entreprise
from Utilisateurs.models.Users import Users as User
from Tva_operations.models.TvaDeclarations import TvaDeclarations as TVADeclaration
from Tva_operations.models.HistoriqueDeclarations import HistoriqueDeclarations as HistoriqueDeclaration
from Utilisateurs.models.UtilisateursEntreprises import UtilisateursEntreprises as UtilisateurEntreprise

from Entreprises.services.create_exercice_for_entreprise import create_exercice_for_entreprise
from Entreprises.services.setup_new_entreprise import setup_new_entreprise

from .serializers import (
    CabinetSerializer, EntrepriseSerializer, UserCollaborateurSerializer,
    UserCollaborateurCreateSerializer, UserCollaborateurUpdateSerializer,
    UtilisateurEntrepriseSerializer, DossierClientSerializer, TVADeclarationSerializer,
    HistoriqueDeclarationSerializer, DashboardStatsSerializer,
    EntrepriseSimpleSerializer, EntrepriseWithDossierSerializer
)

from utils.email_invitation import send_invitation_email

# ─── Valeurs autorisées par la contrainte CHECK de la table ──────────────────
# Doit rester en sync avec tasks.py et le modèle DossierClient.TVA_CHOICES
VALID_PERIODICITE_TVA = {"mensuelle", "trimestrielle"}
VALID_TYPE_IMPOT      = {"IS", "IR"}


class CabinetViewSet(viewsets.ModelViewSet):
    """ViewSet pour gérer les cabinets"""
    queryset = Cabinet.objects.all()
    serializer_class = CabinetSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        return Cabinet.objects.all()
    
    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """Statistiques détaillées du cabinet avec filtrage par rôle"""
        cabinet = self.get_object()
        
        user_email = request.query_params.get('user_email')
        user_role = request.query_params.get('user_role')
        
        print(f"\n{'='*60}")
        print(f"=== STATS CABINET ===")
        print(f"User email: {user_email}")
        print(f"User role: {user_role}")
        print(f"Cabinet ID: {pk}")
        
        if user_role == 'collab' and user_email:
            try:
                user = User.objects.get(email=user_email, cabinet=cabinet)
                entreprises_ids = UtilisateurEntreprise.objects.filter(
                    user=user
                ).values_list('entreprise_id', flat=True)
                
                entreprises_queryset = cabinet.entreprises.filter(id__in=entreprises_ids)
                print(f"✅ Collab - Entreprises filtrées: {list(entreprises_ids)}")
            except User.DoesNotExist:
                print(f"⚠️ User not found")
                entreprises_queryset = cabinet.entreprises.none()
        
        elif user_role == 'lecture':
            entreprises_queryset = cabinet.entreprises.all()
            print(f"✅ Lecture - Toutes les entreprises (lecture seule)")
        
        else:
            entreprises_queryset = cabinet.entreprises.all()
            print(f"✅ Admin - Toutes les entreprises")
        
        entreprises_ids_list = list(entreprises_queryset.values_list('id', flat=True))
        
        entreprises_avec_dossiers = DossierClient.objects.filter(
            entreprise_id__in=entreprises_ids_list
        ).values_list('entreprise_id', flat=True).distinct()
        
        print(f"📝 [DEBUG] Entreprises IDs du cabinet: {entreprises_ids_list}")
        print(f"📝 [DEBUG] Total dossiers clients: {DossierClient.objects.count()}")
        print(f"📝 [DEBUG] Dossiers pour entreprises du cabinet: {DossierClient.objects.filter(entreprise_id__in=entreprises_ids_list).count()}")
        print(f"📝 [DEBUG] Entreprises avec dossiers: {list(entreprises_avec_dossiers)}")
        print(f"📝 [DEBUG] Nombre d'entreprises actives: {len(set(entreprises_avec_dossiers))}")
        
        stats = {
            'total_entreprises': len(entreprises_ids_list),
            'entreprises_actives': len(set(entreprises_avec_dossiers)),
            'total_collaborateurs': cabinet.collaborateurs.filter(actif=True).count(),
            'total_dossiers': cabinet.dossiers.filter(entreprise_id__in=entreprises_ids_list).count(),
            'dossiers_is': cabinet.dossiers.filter(entreprise_id__in=entreprises_ids_list, type_impot='IS').count(),
            'dossiers_ir': cabinet.dossiers.filter(entreprise_id__in=entreprises_ids_list, type_impot='IR').count(),
            'tva_mensuelle': cabinet.dossiers.filter(entreprise_id__in=entreprises_ids_list, periodicite_tva='mensuelle').count(),
            'tva_trimestrielle': cabinet.dossiers.filter(entreprise_id__in=entreprises_ids_list, periodicite_tva='trimestrielle').count(),
            'declarations_tva': TVADeclaration.objects.filter(societe_id__in=entreprises_ids_list).count(),
            'user_role': user_role
        }
        
        print(f"📊 Statistiques calculées:")
        print(f"   - Total entreprises: {stats['total_entreprises']}")
        print(f"   - Total dossiers: {stats['total_dossiers']}")
        print(f"   - Rôle utilisateur: {user_role}")
        print(f"{'='*60}\n")
        
        serializer = DashboardStatsSerializer(stats)
        return Response(serializer.data)
    
    @action(detail=True, methods=['post'])
    def link_enterprises_with_dossiers(self, request, pk=None):
        """
        Lie automatiquement les entreprises qui ont des dossiers clients au cabinet
        POST /api/cabinets/{id}/link_enterprises_with_dossiers/
        """
        cabinet = self.get_object()
        
        print(f"\n{'='*60}")
        print(f"🔗 Liaison automatique des entreprises au cabinet")
        print(f"Cabinet: {cabinet.nom} (ID: {cabinet.id})")
        print(f"{'='*60}")
        
        try:
            dossiers = DossierClient.objects.filter(cabinet=cabinet)
            entreprises_a_lier = set()
            
            for dossier in dossiers:
                if dossier.entreprise:
                    entreprises_a_lier.add(dossier.entreprise)
            
            print(f"\n📝 {len(entreprises_a_lier)} entreprises trouvées avec des dossiers")
            
            liees = 0
            for entreprise in entreprises_a_lier:
                ancien_cabinet = entreprise.cabinet
                entreprise.cabinet = cabinet
                entreprise.save()
                
                if ancien_cabinet != cabinet:
                    liees += 1
                    print(f"✅ {entreprise.nom} lié au cabinet {cabinet.nom}")
                    if ancien_cabinet:
                        print(f"   (était auparavant lié à: {ancien_cabinet.nom})")
                else:
                    print(f"ℹ️ {entreprise.nom} était déjà lié à ce cabinet")
            
            print(f"\n{'='*60}")
            print(f"✅ Liaison terminée: {liees} entreprises liées")
            print(f"{'='*60}\n")
            
            return Response({
                "success": True,
                "message": f"{liees} entreprises liées au cabinet",
                "total_entreprises": len(entreprises_a_lier),
                "cabinet_id": cabinet.id
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            print(f"❌ Erreur: {e}")
            import traceback
            print(traceback.format_exc())
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EntrepriseViewSet(viewsets.ModelViewSet):
    """ViewSet pour gérer les entreprises avec filtrage par rôle"""
    queryset = Entreprise.objects.all()
    serializer_class = EntrepriseSerializer
    permission_classes = [AllowAny]
    
    def get_serializer_class(self):
        cabinet_id = self.request.query_params.get('cabinet', None)
        if cabinet_id:
            return EntrepriseWithDossierSerializer
        return EntrepriseSerializer
    
    def get_queryset(self):
        queryset = Entreprise.objects.select_related('cabinet').prefetch_related('dossiers__responsable')
        
        user_email = self.request.query_params.get('user_email')
        user_role = self.request.query_params.get('user_role')
        cabinet_id = self.request.query_params.get('cabinet', None)
        
        print(f"\n{'='*60}")
        print(f"=== FILTRAGE ENTREPRISES ===")
        print(f"User email: {user_email}")
        print(f"User role: {user_role}")
        print(f"Cabinet ID: {cabinet_id}")
        
        if cabinet_id:
            queryset = queryset.filter(cabinet_id=cabinet_id)
        
        if user_role == 'collab' and user_email:
            try:
                user = User.objects.get(email=user_email, role='collab')
                entreprises_ids = UtilisateurEntreprise.objects.filter(
                    user=user
                ).values_list('entreprise_id', flat=True)
                
                queryset = queryset.filter(id__in=entreprises_ids)
                print(f"✅ Collab - Entreprises filtrées: {list(entreprises_ids)}")
            except User.DoesNotExist:
                print(f"⚠️ Utilisateur collab non trouvé: {user_email}")
                queryset = queryset.none()
        
        elif user_role == 'lecture':
            print(f"✅ Lecture - Toutes les entreprises (lecture seule)")
        
        else:
            print(f"✅ Admin - Toutes les entreprises du cabinet")
        
        statut = self.request.query_params.get('statut', None)
        abonnement = self.request.query_params.get('abonnement', None)
        search = self.request.query_params.get('search', None)
        
        if statut:
            queryset = queryset.filter(statut=statut)
        if abonnement:
            queryset = queryset.filter(abonnement=abonnement)
        if search:
            queryset = queryset.filter(
                Q(nom__icontains=search) |
                Q(email__icontains=search) |
                Q(ice__icontains=search)
            )
        
        print(f"Total entreprises retournées: {queryset.count()}")
        print(f"{'='*60}\n")
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def liste_simple(self, request):
        """Liste simplifiée avec filtrage par rôle"""
        cabinet_id = request.query_params.get('cabinet', None)
        user_email = request.query_params.get('user_email')
        user_role = request.query_params.get('user_role')
        
        queryset = Entreprise.objects.all()
        
        if cabinet_id:
            queryset = queryset.filter(cabinet_id=cabinet_id)
        
        if user_role == 'collab' and user_email:
            try:
                user = User.objects.get(email=user_email, role='collab')
                entreprises_ids = UtilisateurEntreprise.objects.filter(
                    user=user
                ).values_list('entreprise_id', flat=True)
                queryset = queryset.filter(id__in=entreprises_ids)
            except User.DoesNotExist:
                queryset = queryset.none()
        
        serializer = EntrepriseSimpleSerializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def utilisateurs(self, request, pk=None):
        """Liste des utilisateurs assignés à cette entreprise"""
        entreprise = self.get_object()
        assignations = UtilisateurEntreprise.objects.filter(
            entreprise=entreprise
        ).select_related('user')
        
        serializer = UtilisateurEntrepriseSerializer(assignations, many=True)
        return Response(serializer.data)

    def perform_create(self, serializer):
        """
        ✅ Créer une entreprise avec pré-remplissage automatique des infos
        ✅ Puis créer son dossier client via Celery
        ✅ Après création, logger l'ID, créer exercice et setup
        """
        from cabinet.tasks import create_entreprise_async
        import logging
        from threading import Thread

        logger = logging.getLogger(__name__)

        responsable_id = self.request.data.get("responsable_id")
        responsable = None

        if responsable_id:
            try:
                responsable_id = int(responsable_id) if responsable_id else None
                responsable = User.objects.get(id=responsable_id)
            except (User.DoesNotExist, ValueError, TypeError):
                responsable_id = None
                responsable = None

        cabinet_id = self.request.data.get("cabinet_id") or self.request.query_params.get('cabinet')
        print(f"📋 Création entreprise pour cabinet_id={cabinet_id} avec responsable_id={responsable_id}")

        # ✅ Créer l'entreprise via le serializer
        try:
            entreprise = serializer.save()
            print(f"✅ Entreprise créée: {entreprise.nom} (ID: {entreprise.id})")
        except Exception as e:
            print(f"❌ Erreur lors de la création de l'entreprise views: {e}")
            raise

        entreprise_id = entreprise.id
        logger.info(f"---Entreprise créée avec succès. ID: {entreprise_id}")
        try:
            create_exercice_for_entreprise(entreprise_id)
        except Exception as e:
            logger.error(f"Erreur lors de la création de l'exercice: {e}")
        try:
            Thread(target=setup_new_entreprise, args=(entreprise_id,)).start()
        except Exception as e:
            logger.error(f"Erreur lors du setup de la nouvelle entreprise: {e}")

        if not cabinet_id and hasattr(entreprise, 'cabinet_id'):
            cabinet_id = entreprise.cabinet_id
        if cabinet_id is not None:
            try:
                cabinet_id = int(cabinet_id)
            except Exception:
                cabinet_id = None

        # ── Validation des champs contraintes CHECK avant de passer à Celery ─
        raw_periodicite = self.request.data.get("periodicite_tva")
        raw_type_impot  = self.request.data.get("type_impot")

        if raw_periodicite and raw_periodicite not in VALID_PERIODICITE_TVA:
            print(
                f"⚠️ [perform_create] periodicite_tva invalide: '{raw_periodicite}' "
                f"(autorisé: {VALID_PERIODICITE_TVA}) → mise à None"
            )
            raw_periodicite = None

        if raw_type_impot and raw_type_impot not in VALID_TYPE_IMPOT:
            print(
                f"⚠️ [perform_create] type_impot invalide: '{raw_type_impot}' "
                f"(autorisé: {VALID_TYPE_IMPOT}) → mise à None"
            )
            raw_type_impot = None

        dossier_data = {
            'periode':         self.request.data.get("periode") or str(date.today().year),
            'exercice_debut':  self.request.data.get("exercice_debut"),
            'exercice_fin':    self.request.data.get("exercice_fin"),
            'type_impot':      raw_type_impot,       # ← validé
            'periodicite_tva': raw_periodicite,      # ← validé
        }
        print(f"📋 dossier_data validé avant Celery: {dossier_data}")

        envoyer_invitation = self.request.data.get('envoyer_invitation', False)

        # Pré-remplissage automatique
        if responsable and 'email' in serializer.validated_data:
            if not serializer.validated_data.get('email') and responsable.email:
                serializer.validated_data['email'] = responsable.email

        if responsable and 'telephone' in serializer.validated_data:
            if not serializer.validated_data.get('telephone') and responsable.phone:
                serializer.validated_data['telephone'] = responsable.phone

        if responsable and 'adresse' in serializer.validated_data:
            if not serializer.validated_data.get('adresse') and responsable.address:
                serializer.validated_data['adresse'] = responsable.address

        # Lier l'admin du cabinet à l'entreprise
        print(f"🔗 Liaison admin cabinet → entreprise pour cabinet_id={cabinet_id}")
        try:
            admin_user = User.objects.filter(
                cabinet_id=cabinet_id,
                role='admin',
                actif=True
            ).first()

            if admin_user:
                ue, created = UtilisateurEntreprise.objects.update_or_create(
                    user=admin_user,
                    entreprise=entreprise,
                    defaults={
                        'role_local': 'Admin,Comptables'
                    }
                )

                print(
                    f"✅ Admin cabinet lié à l'entreprise | "
                    f"user_id={admin_user.id} | entreprise_id={entreprise.id} | "
                    f"roles=Admin,Comptables"
                )
            else:
                print(f"⚠️ Aucun admin trouvé pour le cabinet_id={cabinet_id}")

        except Exception as e:
            print(f"❌ Erreur liaison admin cabinet → entreprise : {e}")

        entreprise_data = {
            'nom': entreprise.nom,
            'email': entreprise.email,
            'telephone': entreprise.telephone,
            'adresse': entreprise.adresse,
            'cabinet_id': cabinet_id,
        }

        # Lancer la tâche Celery pour créer le dossier client
        try:
            create_entreprise_async.delay(
                cabinet_id=cabinet_id,
                entreprise_data=entreprise_data,
                dossier_data=dossier_data,
                responsable_id=responsable_id,
                envoyer_invitation=envoyer_invitation
            )
            print(f"📤 Tâche Celery lancée pour: {entreprise.nom}")
        except Exception as e:
            print(f"⚠️ Erreur Celery (non bloquant): {e}")

    def destroy(self, request, *args, **kwargs):
        """Supprime une entreprise (admin uniquement)"""
        user_role = request.query_params.get('user_role') or request.data.get('user_role')
        
        if user_role != 'admin':
            return Response(
                {"error": "Seul un administrateur peut supprimer une société."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        entreprise = self.get_object()
        nom_entreprise = entreprise.nom
        
        try:
            dossiers = DossierClient.objects.filter(entreprise=entreprise)
            nb_dossiers = dossiers.count()
            dossiers.delete()
            
            assignations = UtilisateurEntreprise.objects.filter(entreprise=entreprise)
            nb_assignations = assignations.count()
            assignations.delete()
            
            self.perform_destroy(entreprise)
            
            return Response(
                {
                    "success": True,
                    "message": f"La société '{nom_entreprise}' a été supprimée avec succès.",
                    "deleted_dossiers": nb_dossiers,
                    "deleted_assignations": nb_assignations
                },
                status=status.HTTP_200_OK
            )
        except Exception as e:
            return Response(
                {"error": f"Erreur lors de la suppression: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class CollaborateurViewSet(viewsets.ModelViewSet):
    """ViewSet pour gérer les collaborateurs avec filtrage par rôle"""
    queryset = User.objects.all()
    permission_classes = [AllowAny]
    
    def get_serializer_class(self):
        if self.action == 'create':
            return UserCollaborateurCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return UserCollaborateurUpdateSerializer
        return UserCollaborateurSerializer
    
    def get_queryset(self):
        queryset = User.objects.filter(
            Q(cabinet__isnull=False) | Q(role='collab')
        ).select_related('cabinet')
        
        user_email = self.request.query_params.get('user_email')
        user_role = self.request.query_params.get('user_role')
        cabinet_id = self.request.query_params.get('cabinet', None)
        
        print(f"\n{'='*60}")
        print(f"=== FILTRAGE COLLABORATEURS ===")
        print(f"User email: {user_email}")
        print(f"User role: {user_role}")
        
        if cabinet_id:
            queryset = queryset.filter(cabinet_id=cabinet_id)
        
        if user_role == 'collab' and user_email:
            queryset = queryset.filter(email=user_email)
            print(f"✅ Collab - Affiche uniquement lui-même")
        
        elif user_role == 'lecture':
            print(f"✅ Lecture - Affiche tous les collaborateurs (lecture seule)")
        
        else:
            print(f"✅ Admin - Affiche tous les collaborateurs")
        
        print(f"Total collaborateurs retournés: {queryset.count()}")
        print(f"{'='*60}\n")
        
        return queryset
    
    @action(detail=False, methods=['get'], url_path='check-email')
    def check_email(self, request):
        """Check if an email already exists"""
        email = request.query_params.get('email', None)
        if not email:
            return Response({"error": "Email parameter is required."}, status=status.HTTP_400_BAD_REQUEST)

        email_exists = User.objects.filter(email=email).exists()
        return Response({
            "exists": email_exists,
            "message": "This email is already in use." if email_exists else "This email is available."
        }, status=status.HTTP_200_OK)


class DossierClientViewSet(viewsets.ModelViewSet):
    """ViewSet pour gérer les dossiers clients avec filtrage par rôle"""
    queryset = DossierClient.objects.all()
    serializer_class = DossierClientSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        queryset = DossierClient.objects.select_related(
            'cabinet', 'entreprise', 'responsable'
        )
        
        cabinet_id = self.request.query_params.get('cabinet', None)
        user_email = self.request.query_params.get('user_email')
        user_role = self.request.query_params.get('user_role')
        
        if cabinet_id:
            queryset = queryset.filter(cabinet_id=cabinet_id)
        
        if user_role == 'collab' and user_email:
            try:
                user = User.objects.get(email=user_email, role='collab')
                entreprises_ids = UtilisateurEntreprise.objects.filter(
                    user=user
                ).values_list('entreprise_id', flat=True)
                
                queryset = queryset.filter(entreprise_id__in=entreprises_ids)
                print(f"✅ Collab - Dossiers filtrés pour entreprises: {list(entreprises_ids)}")
            except User.DoesNotExist:
                queryset = queryset.none()
        
        elif user_role == 'lecture':
            print(f"✅ Lecture - Tous les dossiers (lecture seule)")
        
        type_impot = self.request.query_params.get('type_impot', None)
        periodicite_tva = self.request.query_params.get('periodicite_tva', None)
        responsable = self.request.query_params.get('responsable', None)
        search = self.request.query_params.get('search', None)
        
        if type_impot:
            queryset = queryset.filter(type_impot=type_impot)
        if periodicite_tva:
            queryset = queryset.filter(periodicite_tva=periodicite_tva)
        if responsable:
            queryset = queryset.filter(responsable_id=responsable)
        if search:
            queryset = queryset.filter(
                Q(entreprise__nom__icontains=search) |
                Q(periode__icontains=search)
            )
        
        return queryset


class TVADeclarationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TVADeclaration.objects.all()
    serializer_class = TVADeclarationSerializer
    permission_classes = [AllowAny]


class HistoriqueDeclarationViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = HistoriqueDeclaration.objects.all()
    serializer_class = HistoriqueDeclarationSerializer
    permission_classes = [AllowAny]
