"""
API views pour le rapprochement bancaire
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404
from django.db.models import Sum, Q
from django.utils import timezone
from .models import RapprochementBancaire, RapprochementMouvement
from core.models.models_tables import ComptesBancaires, MouvementsBancaires, Releve
from .serializers import RapprochementBancaireSerializer, RapprochementMouvementSerializer
from datetime import datetime, timedelta
from decimal import Decimal
import logging
import os
from django.utils import timezone as tz


logger = logging.getLogger(__name__)


class RapprochementBancaireViewSet(viewsets.ModelViewSet):
    def destroy(self, request, *args, **kwargs):
        """
        Lors de la suppression d'un rapprochement, remettre le statut des écritures à 'provisoire'.
        Ajout de prints pour vérifier le changement de statut.
        """
        from core.models.models_tables import EcrituresComptables
        instance = self.get_object()
        mouvements_ids = list(
            RapprochementMouvement.objects.filter(rapprochement=instance).values_list('mouvement_id', flat=True)
        )
        if mouvements_ids:
            # Afficher les statuts avant
            statuts_avant = list(EcrituresComptables.objects.filter(mouvement_id__in=mouvements_ids).values_list('id', 'status'))
            # print(f"[DEBUG] Statuts AVANT suppression rapprochement: {statuts_avant}")
            # Mise à jour
            EcrituresComptables.objects.filter(mouvement_id__in=mouvements_ids).update(status='provisoire')
            # Afficher les statuts après
            statuts_apres = list(EcrituresComptables.objects.filter(mouvement_id__in=mouvements_ids).values_list('id', 'status'))
            # print(f"[DEBUG] Statuts APRÈS suppression rapprochement: {statuts_apres}")
        return super().destroy(request, *args, **kwargs)
    """
    ViewSet pour gérer le rapprochement bancaire
    
    Endpoints:
    - GET /api/revision/rapprochement/ → Lister tous les rapprochements
    - POST /api/revision/rapprochement/ → Créer un nouveau rapprochement
    - GET /api/revision/rapprochement/{id}/ → Détails d'un rapprochement
    - PUT /api/revision/rapprochement/{id}/ → Modifier
    - DELETE /api/revision/rapprochement/{id}/ → Supprimer
    - POST /api/revision/rapprochement/{id}/validate/ → Valider
    - POST /api/revision/rapprochement/{id}/toggle/{mouvement_id}/ → Toggle mouvement
    """
    
    queryset = RapprochementBancaire.objects.all()
    serializer_class = RapprochementBancaireSerializer
    # En développement, permettre l'accès sans authentification
    permission_classes = [AllowAny] if os.getenv('DEBUG', 'True').lower() == 'true' else [IsAuthenticated]
    
    def get_queryset(self):
        """Filtre par entreprise de l'utilisateur"""
        user = self.request.user
        entreprise_id = self.request.query_params.get('entreprise_id')
        # r = RapprochementBancaire.objects.first()
        # print({field.name: getattr(r, field.name) for field in RapprochementBancaire._meta.fields})
        if entreprise_id:
            return RapprochementBancaire.objects.filter(
                entreprise_id=entreprise_id
            ).order_by('-date_fin')
        
        return RapprochementBancaire.objects.all().order_by('-date_fin')

    
    def _get_solde_debut(self ,compte_bancaire_id: int, date_debut):
        """
        Solde début d’un rapprochement bancaire.

        NOUVELLE LOGIQUE :
        1️⃣ S’il existe un rapprochement validé précédent (date_fin < date_debut) :
            → solde_debut = solde_fin_saisi (ou solde_fin_calcule si non saisi) du dernier rapprochement validé
        2️⃣ Sinon, s’il existe un relevé précédent (date_end < date_debut) :
            → solde_debut = solde_end du dernier relevé
        3️⃣ Sinon :
            → solde_debut = solde_init du premier relevé
        4️⃣ Sinon :
            → solde_debut = 0
        """

        from .models import RapprochementBancaire
        from core.models.models_tables import Releve
        from decimal import Decimal

        # 1️⃣ Dernier rapprochement validé AVANT la période
        last_rapprochement = (
            RapprochementBancaire.objects
            .filter(
                compte_bancaire_id=compte_bancaire_id,
                statut='validee',
                date_fin__lt=date_debut
            )
            .order_by('-date_fin', '-date_creation')
            .first()
        )
        if last_rapprochement:
            print("✅ Solde début depuis dernier rapprochement validé")
            print(f"   rapprochement_id={last_rapprochement.id}")
            print(f"   solde_fin_saisi={last_rapprochement.solde_fin_saisi}")
            print(f"   solde_fin_calcule={last_rapprochement.solde_fin_calcule}")
            if last_rapprochement.solde_fin_saisi is not None:
                return Decimal(last_rapprochement.solde_fin_saisi)
            else:
                return Decimal(last_rapprochement.solde_fin_calcule)

        # 2️⃣ Dernier relevé AVANT la période
        last_releve = (
            Releve.objects
            .filter(
                compte_bancaire_id=compte_bancaire_id,
                date_end__lt=date_debut,
                solde_end__isnull=False
            )
            .order_by("-date_end", "-created_at")
            .first()
        )
        if last_releve:
            print("✅ Solde début depuis dernier relevé")
            print(f"   releve_id={last_releve.id}")
            print(f"   solde_end={last_releve.solde_end}")
            return Decimal(last_releve.solde_end)

        # 3️⃣ Premier relevé (cas premier rapprochement)
        first_releve = (
            Releve.objects
            .filter(
                compte_bancaire_id=compte_bancaire_id,
                solde_init__isnull=False
            )
            .order_by("date_init", "created_at")
            .first()
        )
        if first_releve:
            print("⚠️ Premier rapprochement – solde_init utilisé")
            print(f"   releve_id={first_releve.id}")
            print(f"   solde_init={first_releve.solde_init}")
            return Decimal(first_releve.solde_init)

        # 4️⃣ Aucun relevé
        print("❌ Aucun rapprochement ni relevé trouvé → solde début = 0")
        return Decimal("0.00")
    
    def create(self, request, *args, **kwargs):
        """
        Créer un nouveau rapprochement
        Charge automatiquement les mouvements de la période
        Accepte également les champs solde_debut, solde_fin_saisi optionnels du frontend
        """
        entreprise_id = request.data.get('entreprise_id')
        compte_bancaire_id = request.data.get('compte_bancaire_id')
        date_debut = request.data.get('date_debut')
        date_fin = request.data.get('date_fin')
        solde_fin_saisi = request.data.get('solde_fin_saisi')  # Optionnel du frontend
        
        logger.info(f"📥 Création rapprochement: entreprise={entreprise_id}, compte={compte_bancaire_id}, dates={date_debut} à {date_fin}")
        
        if not all([entreprise_id, compte_bancaire_id, date_debut, date_fin]):
            logger.warning(f"⚠️ Données manquantes: {{'entreprise_id': {entreprise_id}, 'compte_bancaire_id': {compte_bancaire_id}, 'date_debut': {date_debut}, 'date_fin': {date_fin}}}")
            return Response(
                {'error': 'entreprise_id, compte_bancaire_id, date_debut et date_fin requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Convertir en types corrects
            entreprise_id = int(entreprise_id)
            compte_bancaire_id = int(compte_bancaire_id)
            
            # Vérifier que l'entreprise existe
            from Entreprises.models import Entreprises
            try:
                entreprise = Entreprises.objects.get(id=entreprise_id)
                logger.info(f"✅ Entreprise trouvée: {entreprise.nom}")
            except Entreprises.DoesNotExist:
                logger.error(f"❌ Entreprise {entreprise_id} non trouvée")
                return Response(
                    {'error': f'Entreprise {entreprise_id} non trouvée'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Vérifier que le compte bancaire existe
            from core.models.models_tables import ComptesBancaires
            try:
                compte = ComptesBancaires.objects.get(id=compte_bancaire_id)
                logger.info(f"✅ Compte bancaire trouvé: {compte.nom_banque}")
            except ComptesBancaires.DoesNotExist:
                logger.error(f"❌ Compte bancaire {compte_bancaire_id} non trouvé")
                return Response(
                    {'error': f'Compte bancaire {compte_bancaire_id} non trouvé'},
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Créer le rapprochement
            solde_debut = self._get_solde_debut(compte_bancaire_id, date_debut)
            logger.info(f"💰 Solde de début calculé: {solde_debut}")
            
            rapprochement = RapprochementBancaire.objects.create(
                entreprise_id=entreprise_id,
                compte_bancaire_id=compte_bancaire_id,
                date_debut=date_debut,
                date_fin=date_fin,
                utilisateur_creation=str(request.user),
                solde_debut=solde_debut,
                solde_fin_saisi=Decimal(str(solde_fin_saisi)) if solde_fin_saisi else None,
            )
            
            logger.info(f"✅ Rapprochement créé: ID={rapprochement.id}")
            
            # Charger les mouvements de la période (statut: "non rapproché" au départ)
            self._load_mouvements(rapprochement, date_debut, date_fin)
            
            logger.info(f"✅ Mouvements chargés pour rapprochement {rapprochement.id}")
            
            serializer = self.get_serializer(rapprochement)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        
        except Exception as e:
            import traceback
            logger.error(f"❌ Erreur lors de la création du rapprochement: {e}")
            logger.error(f"Traceback: {traceback.format_exc()}")
            return Response(
                {'error': str(e), 'detail': traceback.format_exc()},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post', 'put'])
    def set_mouvements(self, request, pk=None):
        from django.utils import timezone as tz
        from core.models.models_tables import EcrituresComptables

        try:
            rapprochement = self.get_object()
            print(f"[DEBUG] Rapprochement ID: {rapprochement.id}")

            mouvements_rapproches = request.data.get('mouvements_rapproches', [])
            print("[DEBUG] mouvements_rapproches reçus:", mouvements_rapproches)

            if not isinstance(mouvements_rapproches, list):
                return Response(
                    {"error": "mouvements_rapproches doit être une liste"},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # ✅ Mise à jour des lignes de rapprochement
            qs = RapprochementMouvement.objects.filter(
                rapprochement=rapprochement,
                id__in=mouvements_rapproches
            )

            print("[DEBUG] lignes trouvées:", qs.count())

            # Récupérer les IDs des mouvements bancaires concernés
            mouvements_ids = list(qs.values_list('mouvement_id', flat=True))
            print(f"[DEBUG] Mouvements bancaires IDs: {mouvements_ids}")

            # Mettre à jour les lignes de rapprochement
            updated = qs.update(
                rapproché=True,
                date_rapprochement=tz.now()
            )
            print("[DEBUG] lignes mises à jour:", updated)

            # ✅ NOUVEAU: Mettre à jour le statut des écritures comptables
            if mouvements_ids:
                ecritures_updated = EcrituresComptables.objects.filter(
                    mouvement_id__in=mouvements_ids
                ).update(
                    status='rapproché'
                )
                print(f"[DEBUG] Écritures comptables mises à jour: {ecritures_updated}")

            # Recalculer le solde fin
            rapprochement.calculer_solde_fin()

            # Valider si possible
            if rapprochement.can_validate():
                rapprochement.validate(request.user)
                print("[DEBUG] rapprochement VALIDÉ")
            else:
                rapprochement.save()
                print("[DEBUG] rapprochement NON validé")

            rapprochement.refresh_from_db()

            # Debug: afficher les mouvements rapprochés
            for rm in RapprochementMouvement.objects.filter(
                rapprochement=rapprochement,
                rapproché=True
            ):
                print(
                    f"[DEBUG APRÈS] id={rm.id} "
                    f"mouvement_id={rm.mouvement_id} "
                    f"rapproché={rm.rapproché} "
                    f"date={rm.date_rapprochement}"
                )

            serializer = self.get_serializer(rapprochement)
            return Response(serializer.data, status=status.HTTP_200_OK)

        except Exception as e:
            import traceback
            print("[ERROR]", e)
            print(traceback.format_exc())
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )

    
    @action(detail=True, methods=['post'])
    def validate(self, request, pk=None):
        """Valider un rapprochement (si écart = 0)"""
        rapprochement = self.get_object()
        
        # Recalculer les soldes avant validation
        rapprochement.calculer_solde_fin()
        
        if not rapprochement.can_validate():
            return Response(
                {
                    'error': f'Impossible de valider. Écart: {rapprochement.ecart}, '
                             f'Solde fin saisi: {rapprochement.solde_fin_saisi}'
                },
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            rapprochement.validate(request.user)
            serializer = self.get_serializer(rapprochement)
            return Response(serializer.data)
        except ValueError as e:
            return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        
    @action(detail=True, methods=['post'])
    def unset_mouvements(self, request, pk=None):
        """Annuler le rapprochement de certains mouvements"""
        from core.models.models_tables import EcrituresComptables
        
        try:
            rapprochement = self.get_object()
            mouvements_a_decocher = request.data.get('mouvements_a_decocher', [])
            
            if not isinstance(mouvements_a_decocher, list):
                return Response(
                    {"error": "mouvements_a_decocher doit être une liste"},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Récupérer les lignes de rapprochement
            qs = RapprochementMouvement.objects.filter(
                rapprochement=rapprochement,
                id__in=mouvements_a_decocher
            )
            
            # Récupérer les IDs des mouvements bancaires
            mouvements_ids = list(qs.values_list('mouvement_id', flat=True))
            
            # Mettre à jour les lignes de rapprochement
            qs.update(
                rapproché=False,
                date_rapprochement=None
            )
            
            # ✅ Remettre le statut des écritures à 'provisoire'
            if mouvements_ids:
                EcrituresComptables.objects.filter(
                    mouvement_id__in=mouvements_ids
                ).update(
                    status='provisoire'
                )

            print(f"statuts0001", EcrituresComptables.objects.filter(mouvement_id__in=mouvements_ids).values_list('status', flat=True))
            # Recalculer le solde
            rapprochement.calculer_solde_fin()
            rapprochement.save()
            
            serializer = self.get_serializer(rapprochement)
            return Response(serializer.data, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def toggle(self, request, pk=None):
        """Toggle le statut rapproché d'un mouvement"""
        from core.models.models_tables import EcrituresComptables
        
        rapprochement = self.get_object()
        mouvement_id = request.data.get('mouvement_id')
        
        if not mouvement_id:
            return Response(
                {'error': 'mouvement_id requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            rm = get_object_or_404(
                RapprochementMouvement,
                rapprochement=rapprochement,
                mouvement_id=mouvement_id
            )
            
            # Basculer le statut
            rm.rapproché = not rm.rapproché
            if rm.rapproché:
                rm.date_rapprochement = timezone.now()
                # ✅ Mettre à jour l'écriture comptable
                EcrituresComptables.objects.filter(
                    mouvement_id=mouvement_id
                ).update(status='rapproché')
            else:
                rm.date_rapprochement = None
                # ✅ Remettre l'écriture à 'provisoire'
                EcrituresComptables.objects.filter(
                    mouvement_id=mouvement_id
                ).update(status='provisoire')
            
            rm.save()
            
            # Recalculer les soldes
            rapprochement.calculer_solde_fin()
            
            serializer = self.get_serializer(rapprochement)
            return Response(serializer.data)
        
        except Exception as e:
            logger.error(f"Erreur lors du toggle: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['put'])
    def update_solde_fin(self, request, pk=None):
        """Mettre à jour le solde de fin saisi"""
        rapprochement = self.get_object()
        solde_fin_saisi = request.data.get('solde_fin_saisi')
        
        if solde_fin_saisi is None:
            return Response(
                {'error': 'solde_fin_saisi requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            rapprochement.solde_fin_saisi = Decimal(str(solde_fin_saisi))
            rapprochement.calculer_solde_fin()
            rapprochement.save()
            
            serializer = self.get_serializer(rapprochement)
            return Response(serializer.data)
        
        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    from decimal import Decimal
    from django.db.models import Sum
    from core.models.models_tables import Releve, MouvementsBancaires



    
    def _load_mouvements(self, rapprochement: RapprochementBancaire, 
                         date_debut: str, date_fin: str):
        """
        Charge les mouvements bancaires de la période
        dans la table RapprochementMouvement
        """
        try:
            mouvements = MouvementsBancaires.objects.filter(
                compte_bancaire_id=rapprochement.compte_bancaire_id,
                date_operation__gte=date_debut,
                date_operation__lte=date_fin
            )
            
            rapproches = 0
            non_rapproches = 0
            
            for mouvement in mouvements:
                rm, created = RapprochementMouvement.objects.get_or_create(
                    rapprochement=rapprochement,
                    mouvement=mouvement,
                    defaults={
                        'montant': mouvement.montant or 0,
                        'type_operation': mouvement.sens or 'DEBIT',
                        'rapproché': False,
                    }
                )
                
                if not rm.rapproché:
                    non_rapproches += 1
                else:
                    rapproches += 1
            
            rapprochement.mouvements_rapproches_count = rapproches
            rapprochement.mouvements_non_rapproches_count = non_rapproches
            rapprochement.save()
        
        except Exception as e:
            logger.error(f"Erreur load_mouvements: {e}")
    
    @action(detail=False, methods=['post'])
    def count_mouvements(self, request):
        """
        Compte le nombre de mouvements pour une période et un compte
        SANS créer de rapprochement (utilisé pour afficher le badge)
        
        Paramètres:
        - compte_bancaire_id: ID du compte
        - date_debut: Date de début (YYYY-MM-DD)
        - date_fin: Date de fin (YYYY-MM-DD)
        
        Retourne:
        {
          "count": 87,
          "message": "87 mouvements trouvés"
        }
        """
        compte_bancaire_id = request.data.get('compte_bancaire_id')
        date_debut = request.data.get('date_debut')
        date_fin = request.data.get('date_fin')
        
        if not all([compte_bancaire_id, date_debut, date_fin]):
            return Response(
                {'error': 'compte_bancaire_id, date_debut et date_fin requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Compter directement les mouvements pour la période
            count = MouvementsBancaires.objects.filter(
                compte_bancaire_id=compte_bancaire_id,
                date_operation__gte=date_debut,
                date_operation__lte=date_fin
            ).count()
            
            logger.info(f"✅ Count mouvements: compte={compte_bancaire_id}, période={date_debut}→{date_fin}, count={count}")
            
            return Response({
                'count': count,
                'message': f'{count} mouvements trouvés'
            })
        
        except Exception as e:
            logger.error(f"Erreur count_mouvements: {e}")
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=False, methods=['post'])
    def get_solde_debut(self, request):
        """
        Récupère le solde de début pour un compte à une date donnée
        
        Paramètres:
        - compte_bancaire_id: ID du compte
        - date_debut: Date de début (YYYY-MM-DD)
        
        Retourne:
        {
          "solde_debut": 12345.67
        }
        """
        compte_bancaire_id = request.data.get('compte_bancaire_id')
        date_debut = request.data.get('date_debut')
        logger.info(f"📥 get_solde_debut reçu: compte={compte_bancaire_id}, date={date_debut}")
        if not compte_bancaire_id or not date_debut:
            logger.warning(f"⚠️ Paramètres manquants: compte={compte_bancaire_id}, date={date_debut}")
            return Response(
                {'error': 'compte_bancaire_id et date_debut requis'},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            solde_debut = self._get_solde_debut(compte_bancaire_id, date_debut)
            logger.info(f"✅ Get solde_debut: compte={compte_bancaire_id}, date={date_debut}, solde={solde_debut}")
            response_data = {
                'solde_debut': float(solde_debut)
            }
            logger.info(f"📤 Retour: {response_data}")
            return Response(response_data)
        except Exception as e:
            logger.error(f"❌ Erreur get_solde_debut: {e}")
            import traceback
            logger.error(traceback.format_exc())
            return Response(
                {'error': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        # S'il arrive ici (ce qui ne devrait pas arriver), retourner une erreur générique
        return Response({'error': 'Erreur inconnue'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
