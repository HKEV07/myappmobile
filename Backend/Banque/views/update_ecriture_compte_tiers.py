from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from core.models.models_tables import EcrituresComptables, MouvementsBancaires, Factures
import json

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def update_ecriture_compte_tiers(request):
    """
    Met à jour l'écriture comptable en remplaçant le compte en attente par le compte tiers
    et change le statut du mouvement à "justifié"
    """
    try:
        data = json.loads(request.body)
        mouvement_id = data.get('mouvement_id')
        compte_tiers = data.get('compte_tiers')
        facture_id = data.get('facture_id')
        entreprise_id = request.query_params.get('entreprise_id')

        if not all([mouvement_id, compte_tiers, entreprise_id]):
            return Response({
                'success': False,
                'error': 'Paramètres manquants'
            }, status=400)

        print(f"📌 Mise à jour écriture: mouvement={mouvement_id}, compte_tiers={compte_tiers}")

        # 🔹 Récupérer le mouvement
        mouvement = MouvementsBancaires.objects.filter(
            id_mouvement=mouvement_id,
            entreprise_id=entreprise_id
        ).first()

        if not mouvement:
            return Response({
                'success': False,
                'error': 'Mouvement non trouvé'
            }, status=404)

        # 🔹 Mettre à jour le statut du mouvement à "justifié"
        mouvement.statut = 'Justifiée'
        mouvement.facture_justificatif = facture_id
        mouvement.save()
        print(f"✅ Mouvement {mouvement_id} marqué comme justifié")

        # 🔹 Récupérer l'écriture liée au mouvement
        ecriture = EcrituresComptables.objects.filter(
            mouvement_id=mouvement_id
        ).first()

        if not ecriture:
            return Response({
                'success': False,
                'error': 'Écriture non trouvée'
            }, status=404)

        # 🔹 Déterminer le compte en attente à remplacer
        # Si c'est un CRÉDIT (débit du mouvement) → compte en attente = 449700
        # Si c'est un DÉBIT (crédit du mouvement) → compte en attente = 349700
        compte_en_attente = None
        if mouvement.Sens and mouvement.Sens.lower() == 'credit':
            compte_en_attente = '449700'
        elif mouvement.Sens and mouvement.Sens.lower() == 'debit':
            compte_en_attente = '349700'

        # 🔹 Chercher la ligne d'écriture avec le compte en attente et la remplacer
        if compte_en_attente:
            # Récupérer les écritures détaillées via la table de liaison
            from core.models.models_tables import LignesEcritures
            
            ligne = LignesEcritures.objects.filter(
                ecriture_id=ecriture.id_ecriture,
                compte=compte_en_attente
            ).first()

            if ligne:
                # Remplacer le compte en attente par le compte tiers
                ligne.compte = compte_tiers
                ligne.save()
                print(f"✅ Compte remplacé: {compte_en_attente} → {compte_tiers}")
            else:
                # Si la ligne n'existe pas, chercher juste par compte (au cas où)
                ligne = LignesEcritures.objects.filter(
                    ecriture_id=ecriture.id_ecriture,
                    compte__startswith='44'  # Compte d'attente créditeur
                ).first()
                
                if not ligne:
                    ligne = LignesEcritures.objects.filter(
                        ecriture_id=ecriture.id_ecriture,
                        compte__startswith='34'  # Compte d'attente débiteur
                    ).first()

                if ligne:
                    ligne.compte = compte_tiers
                    ligne.save()
                    print(f"✅ Compte remplacé (fallback): {ligne.compte} → {compte_tiers}")

        # 🔹 Changer le statut du mouvement à "justifié"
        mouvement.statut = "justifié"
        mouvement.save()
        print(f"✅ Statut du mouvement changé à 'justifié'")

        return Response({
            'success': True,
            'message': f'Écriture mise à jour avec le compte tiers: {compte_tiers}',
            'facture_id': facture_id,
            'ecriture_id': ecriture.id_ecriture,
            'statut': 'justifié'
        }, status=200)

    except json.JSONDecodeError:
        return Response({
            'success': False,
            'error': 'Format JSON invalide'
        }, status=400)
    except Exception as e:
        print(f"❌ Erreur lors de la mise à jour: {str(e)}")
        import traceback
        traceback.print_exc()
        return Response({
            'success': False,
            'error': str(e)
        }, status=500)
