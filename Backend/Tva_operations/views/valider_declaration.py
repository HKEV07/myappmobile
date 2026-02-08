# views/tva_views.py
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from django.views.decorators.csrf import csrf_protect
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.http import FileResponse
from datetime import datetime
import json
from Tva_operations.services.inserer_tva_declaration import inserer_tva_declaration
from Tva_operations.services.update_historique import update_historique
from Tva_operations.services.insert_tva_declaration_ligne import insert_tva_declaration_ligne
from Tva_operations.services.generate_zip import generate_zip


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def set_tva_doc(request):
    """
    Endpoint DRF pour générer une déclaration TVA avec factures et PDF.
    Reçoit :
    - declaration_id
    - file (PDF)
    - factures (JSON)
    Retourne : un fichier ZIP
    """
    try:
        current_user = request.user
        declaration_id = request.data.get("declaration_id")
        if not declaration_id:
            return Response({"status": "error", "message": "Paramètre 'declaration_id' manquant"}, status=400)

        file = request.FILES.get("file")
        factures_json = request.data.get("factures")
        factures = json.loads(factures_json) if factures_json else []

        if not factures:
            return Response({"status": "error", "message": "Aucune facture reçue"}, status=400)

        # Extraire année et mois à partir de la première facture
        date_str = factures[0]["dateFacture"]
        annee, mois, _ = map(int, date_str.split("-"))

        # Calculer les totaux
        total_ht_collecte = sum(float(f["montantHT"]) for f in factures if f["type_op"] == "collectée")
        total_tva_collecte = sum(float(f["tva"]) for f in factures if f["type_op"] == "collectée")
        total_ht_deductible = sum(float(f["montantHT"]) for f in factures if f["type_op"] == "déductible")
        total_tva_deductible = sum(float(f["tva"]) for f in factures if f["type_op"] == "déductible")

        entreprise_id = request.GET.get("entreprise_id")

        # Créer déclaration principale
        tva_declaration_id = inserer_tva_declaration(
            societe_id=entreprise_id,
            periode=mois,
            annee=annee,
            total_ht_collecte=total_ht_collecte,
            total_tva_collecte=total_tva_collecte,
            total_ht_deductible=total_ht_deductible,
            total_tva_deductible=total_tva_deductible,
            locked=False
        )

        # Ajouter historique
        update_historique(declaration_id, action="Génération EDI", commentaire="Fichier XML prêt pour DGI")

        # Insérer chaque ligne de TVA
        for f in factures:
            insert_tva_declaration_ligne(
                tva_declaration_id=tva_declaration_id,
                type_op=f["type_op"],
                taux=float(f["tauxTVA"]),
                total_ht=float(f["montantHT"]),
                total_tva=float(f["tva"])
            )

        # Générer ZIP
        zip_file = generate_zip(factures, entreprise_id, annee, mois)

        # Retourner fichier ZIP
        return FileResponse(
            open(zip_file, 'rb'),
            as_attachment=True,
            filename="declaration_tva.zip"
        )

    except Exception as e:
        print("❌ Erreur insertion TVA:", str(e))
        return Response({"status": "error", "message": str(e)}, status=500)
