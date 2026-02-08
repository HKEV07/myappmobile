from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404
from core.models.models_tables import LignesFactures


@api_view(["PUT"])
def update_ligne_facture(request, ligne_id):
    """
    Mise à jour d'une ligne de facture (ORM)
    """
    ligne = get_object_or_404(LignesFactures, id_ligne=ligne_id)

    data = request.data  # équivalent de request.json
    print("Data received for update:", data)

    # Mise à jour des champs
    ligne.compte = data.get("compte", ligne.compte)
    ligne.description = data.get("description", ligne.description)
    ligne.montant_ht = data.get("montant_ht", ligne.montant_ht)
    ligne.taux_tva = data.get("taux_tva", ligne.taux_tva)

    # (Optionnel) recalcul TVA / TTC si nécessaire
    if "montant_ht" in data or "taux_tva" in data:
        ligne.montant_tva = ligne.montant_ht * ligne.taux_tva / 100
        ligne.montant_ttc = ligne.montant_ht + ligne.montant_tva

    ligne.save()

    return Response(
        {
            "id_ligne": ligne.id_ligne,
            "id_facture": ligne.id_facture_id,
            "compte": ligne.compte,
            "description": ligne.description,
            "montant_ht": ligne.montant_ht,
            "taux_tva": ligne.taux_tva,
            "montant_tva": ligne.montant_tva,
            "montant_ttc": ligne.montant_ttc,
        },
        status=status.HTTP_200_OK
    )
