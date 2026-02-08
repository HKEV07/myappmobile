from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
from datetime import datetime

from core.models.models_tables import FacturationFacture


@api_view(["PATCH"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def update_facture_statut(request, facture_id):
    """
    Met à jour uniquement le statut d'une facture
    """
    data = request.data

    if not data or "statut" not in data:
        return Response(
            {"success": False, "error": "Le champ 'statut' est requis"},
            status=status.HTTP_400_BAD_REQUEST
        )

    statuts_valides = ["En attente", "Envoyée", "Payée", "Annulée", "Partiellement payée"]
    nouveau_statut = data["statut"]

    if nouveau_statut not in statuts_valides:
        return Response(
            {
                "success": False,
                "error": f"Statut invalide. Valeurs acceptées: {', '.join(statuts_valides)}"
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        facture = FacturationFacture.objects.get(id=facture_id)
    except FacturationFacture.DoesNotExist:
        return Response(
            {"success": False, "error": "Facture non trouvée"},
            status=status.HTTP_404_NOT_FOUND
        )

    ancien_statut = facture.statut
    facture.statut = nouveau_statut

    # Si la facture passe à Payée, créer un enregistrement de paiement effectif si nécessaire
    if nouveau_statut == "Payée":
        from core.models.models_tables import PaiementsEffectuesFacture
        # Éviter les doublons : si un paiement existe déjà pour ce numéro, on ne crée pas
        existing = PaiementsEffectuesFacture.objects.filter(facture_numero=facture.numero, entreprise_id=facture.entreprise_0_id).exists()
        if not existing:
            montant = float(getattr(facture, 'montant_ttc', 0) or 0)
            numero_paiement = f"AUTO-PAY-{facture.id}-{int(datetime.now().timestamp())}"
            PaiementsEffectuesFacture.objects.create(
                facture_numero=facture.numero,
                mode_paiement='Indéfini',
                montant=montant,
                numero_paiement=numero_paiement,
                justificatif='Paiement automatique à la mise à jour du statut',
                notes='Paiement créé automatiquement lors du marquage Payée',
                date_effectue=datetime.now().date(),
                statut='effectue',
                entreprise_id=facture.entreprise_0_id,
                date_creation=datetime.now(),
            )
            # Mettre à jour l'encaissement sur la facture
            try:
                facture.encaisse = montant
            except Exception:
                pass

    facture.date_modification = datetime.now()
    facture.save(update_fields=['statut', 'date_modification', 'encaisse'] if getattr(facture, 'encaisse', None) is not None else ['statut', 'date_modification'])

    print(f"Statut de la facture {facture_id} mis à jour: {ancien_statut} → {nouveau_statut}")

    return Response(
        {
            "success": True,
            "message": f"Statut mis à jour avec succès: {ancien_statut} → {nouveau_statut}",
            "ancien_statut": ancien_statut,
            "nouveau_statut": nouveau_statut
        },
        status=status.HTTP_200_OK
    )
