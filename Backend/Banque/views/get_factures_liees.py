from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from core.models.models_tables import MouvementsBancaires, PaiementsFactures

from django.db import transaction
from rest_framework.response import Response
from django.db.models import Count

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_factures_liees(request):
    """
    Récupère les factures liées à une transaction bancaire
    
    Query params:
    - mouvement_id: ID du mouvement bancaire
    - type: 'achat' ou 'vente' (optionnel, pour filter)
    """
    try:
        mouvement_id = request.query_params.get('mouvement_id')
        type_facture = request.query_params.get('type', '').lower()

        # Vérification stricte du mouvement_id
        if not mouvement_id or mouvement_id == 'undefined' or not str(mouvement_id).isdigit():
            return Response({"error": "mouvement_id requis et doit être un entier valide"}, status=400)

        mouvement_id_int = int(mouvement_id)

        # Récupérer le mouvement
        mouvement = MouvementsBancaires.objects.filter(id=mouvement_id_int).first()
        if not mouvement:
            return Response({"error": "Mouvement non trouvé"}, status=404)
        
        # Récupérer les paiements associés à ce mouvement
        paiements = PaiementsFactures.objects.filter(mouvement_bancaire_id=mouvement_id_int).select_related('facture', 'facture__tiers')
        
        factures_liees = []
        
        for paiement in paiements:
            if paiement.facture:
                facture = paiement.facture
                facture_type = (getattr(facture, 'type_facture', '') or 'achat').lower()
                
                if not type_facture or type_facture == facture_type:
                    # Récupérer le libellé depuis le tiers ou le numero de facture
                    libelle = 'Facture'
                    if facture.tiers and facture.tiers.nom:
                        libelle = facture.tiers.nom
                    elif facture.numero_facture:
                        libelle = f"Facture {facture.numero_facture}"
                    
                    montant = float(getattr(facture, 'montant_ttc', 0) or 0)
                    date = getattr(facture, 'date_facture', None)
                    statut = getattr(facture, 'statut', '')
                    
                    factures_liees.append({
                        'id': facture.id,
                        'numero_facture': facture.numero_facture or '',  # 🆕 Ajouter le numéro de facture
                        'type': facture_type,
                        'date': date.isoformat() if date else None,
                        'libelle': libelle,
                        'montant': montant,
                        'statut': statut or '',
                        'paiement_id': paiement.id,
                    })
        
        return Response({
            'mouvement_id': mouvement_id,
            'factures': factures_liees,
            'count': len(factures_liees),
        })
    
    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response({"error": str(e)}, status=500)


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def rejeter_facture_banque(request):
    """
    Rejette la liaison entre une facture et un mouvement bancaire
    """
    try:
        paiement_id = request.data.get('paiement_id')
        mouvement_id = request.data.get('mouvement_id')

        print("➡️ Requête reçue")
        print("paiement_id =", paiement_id)
        print("mouvement_id =", mouvement_id)

        if not paiement_id or not mouvement_id:
            return Response(
                {"error": "paiement_id et mouvement_id requis"},
                status=400
            )

        with transaction.atomic():

            # 🔹 Paiement
            paiement = PaiementsFactures.objects.select_related('facture').filter(
                id=paiement_id,
                mouvement_bancaire_id=mouvement_id
            ).first()

            print("Paiement trouvé :", paiement)

            if not paiement:
                return Response(
                    {"error": "Paiement non trouvé"},
                    status=404
                )

            facture = paiement.facture
            print("Facture liée :", facture)

            # 🔹 Supprimer le paiement
            paiement.delete()
            print("✅ Paiement supprimé")

            # 🔹 Gestion statut facture
            if facture:
                nb_paiements_restants = PaiementsFactures.objects.filter(
                    facture=facture
                ).count()

                print("Nombre de paiements restants :", nb_paiements_restants)

                if nb_paiements_restants == 0:
                    facture.statut = ''
                    print("➡️ Statut facture reset (aucun paiement)")
                else:
                    facture.statut = 'Partiellement payée'
                    print("➡️ Statut facture = Partiellement payée")

                facture.save()

            # 🔹 Reset mouvement bancaire
            mouvement = MouvementsBancaires.objects.filter(id=mouvement_id).first()
            print("Mouvement bancaire :", mouvement)

            if mouvement:
                mouvement.statut_validation = 'À valider'
                mouvement.save()
                print("➡️ Mouvement reset à 'À valider'")

        return Response({
            "message": "Facture rejetée avec succès",
            "paiement_id": paiement_id,
            "mouvement_id": mouvement_id
        })

    except Exception as e:
        import traceback
        traceback.print_exc()
        return Response(
            {"error": str(e)},
            status=500
        )

