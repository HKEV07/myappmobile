# from rest_framework.decorators import api_view, authentication_classes, permission_classes
# from rest_framework.authentication import SessionAuthentication
# from rest_framework.permissions import IsAuthenticated
# from rest_framework.response import Response
# import fitz ,json ,os
# from dotenv import load_dotenv
# from openai import AzureOpenAI

# load_dotenv()

# # Initialiser le client Azure OpenAI
# api_key = os.getenv("AZURE_OPENAI_KEY")
# endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
# deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT")

# if not api_key or not endpoint or not deployment_name:
#     raise RuntimeError("⚠️ Vérifiez vos variables d'environnement : clé API, endpoint ou deployment manquant.")

# client = AzureOpenAI(
#     api_key=api_key,
#     azure_endpoint=endpoint,
#     api_version="2024-02-15-preview"
# )

# @api_view(['POST'])
# @authentication_classes([SessionAuthentication])
# @permission_classes([IsAuthenticated])
# def extract_invoice_banque(request):
#     current_user = request.user

#     user_info = request.data.get("user_info")
#     if not user_info:
#         return Response({"error": "Aucune information utilisateur fournie"}, status=400)

#     try:
#         user_info = json.loads(user_info)
#         current_user_id = user_info["user"]["id"]
#         current_user_a = user_info["user"]["denomination"]
#     except (json.JSONDecodeError, KeyError) as e:
#         return Response({"error": f"❌ Erreur dans user_info: {e}"}, status=400)

#     pdf_file = request.FILES.get('pdf')
#     if not pdf_file:
#         return Response({"error": "No PDF provided"}, status=400)

#     pdf_bytes = pdf_file.read()

#     try:
#         doc = fitz.open(stream=pdf_bytes, filetype="pdf")
#         full_text = "".join([page.get_text() for page in doc])

#         if not full_text.strip():
#             return Response({"error": "No extractable text found in PDF. It might be scanned."}, status=400)

#         system_prompt = """
#         You are a specialist in comprehending receipts and invoices.
#         Input invoice text will be provided to you,
#         and your task is to respond to questions based on the content.
#         """

#         user_prompt = f"""
#         Here is the invoice text:

#         {full_text}

#         Extract all relevant invoice fields value as JSON:
#         {{
#             "fields": [
#                 {{"label": "Date de la facture", "value": ""}},
#                 {{"label": "Fournisseurs", "value": ""}}, 
#                 {{"label": "Client", "value": ""}},
#                 {{"label": "Numéro de facture", "value": ""}},
#                 {{"label": "Catégorie de dépense", "value": ""}}, 
#                 {{"label": "Type", "value": ""}},
#                 {{"label": "Devise", "value": ""}},
#                 {{"label": "HT", "value": ""}},
#                 {{"label": "TVA", "value": ""}},
#                 {{"label": "TTC", "value": ""}}
#             ]
#         }}

#         Return a complete and valid JSON object. Don't show any other text in the response.
#         If the returned JSON contains ```json or ```, remove them.
#         """

#         response = client.chat.completions.create(
#             model=deployment_name,
#             messages=[
#                 {"role": "system", "content": system_prompt},
#                 {"role": "user", "content": user_prompt},
#             ],
#         )

#         output_text = response.choices[0].message.content

#         return Response({"result": output_text})

#     except Exception as e:
#         return Response({"error": str(e)}, status=500)

from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db import transaction
import fitz
import json
import os

from dotenv import load_dotenv
from openai import AzureOpenAI

from core.models.models_tables import (
    MouvementsBancaires,
    PaiementsFactures,
    Factures
)

load_dotenv()

# =========================
# Azure OpenAI config
# =========================
api_key = os.getenv("AZURE_OPENAI_KEY")
endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT")

if not api_key or not endpoint or not deployment_name:
    raise RuntimeError(
        "⚠️ Vérifiez vos variables d'environnement : AZURE_OPENAI_KEY, ENDPOINT ou DEPLOYMENT"
    )

client = AzureOpenAI(
    api_key=api_key,
    azure_endpoint=endpoint,
    api_version="2024-02-15-preview"
)

# =====================================================
# 🔹 Fonction de vérification (séparée)
# =====================================================
def facture_deja_liee_au_mouvement(numero_facture, mouvement_id):
    """
    Vérifie si une facture est déjà liée
    au même mouvement bancaire
    """
    if not numero_facture or not mouvement_id:
        return False

    return PaiementsFactures.objects.filter(
        facture__numero_facture=numero_facture,
        mouvement_bancaire_id=mouvement_id
    ).exists()


# =====================================================
# 🔹 API extraction facture bancaire
# =====================================================
@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def extract_invoice_banque(request):
    """
    Extrait les données d'une facture PDF
    et vérifie si elle est déjà liée au mouvement bancaire
    """

    # -----------------------------
    # Inputs obligatoires
    # -----------------------------
    mouvement_id = request.data.get("mouvement_id")
    user_info = request.data.get("user_info")
    pdf_file = request.FILES.get("pdf")

    if not mouvement_id:
        return Response({"error": "mouvement_id requis"}, status=400)

    if not user_info:
        return Response({"error": "user_info requis"}, status=400)

    if not pdf_file:
        return Response({"error": "PDF requis"}, status=400)

    # -----------------------------
    # Parse user_info
    # -----------------------------
    try:
        user_info = json.loads(user_info)
        current_user_id = user_info["user"]["id"]
    except Exception as e:
        return Response(
            {"error": f"Erreur user_info : {e}"},
            status=400
        )

    # -----------------------------
    # Lire le PDF
    # -----------------------------
    try:
        pdf_bytes = pdf_file.read()
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        full_text = "".join([page.get_text() for page in doc])

        if not full_text.strip():
            return Response(
                {"error": "Aucun texte extractible (PDF scanné ?)"},
                status=400
            )

    except Exception as e:
        return Response(
            {"error": f"Erreur lecture PDF : {e}"},
            status=500
        )

    # -----------------------------
    # Prompts OpenAI
    # -----------------------------
    system_prompt = """
    You are a specialist in comprehending receipts and invoices.
    Extract structured invoice data accurately.
    """

    user_prompt = f"""
    Here is the invoice text:

    {full_text}

    Extract invoice fields as valid JSON only:

    {{
        "fields": [
            {{"label": "Date de la facture", "value": ""}},
            {{"label": "Fournisseur", "value": ""}},
            {{"label": "Client", "value": ""}},
            {{"label": "Numéro de facture", "value": ""}},
            {{"label": "Catégorie de dépense", "value": ""}},
            {{"label": "Type", "value": ""}},
            {{"label": "Devise", "value": ""}},
            {{"label": "HT", "value": ""}},
            {{"label": "TVA", "value": ""}},
            {{"label": "TTC", "value": ""}}
        ]
    }}

    Return only valid JSON. No markdown. No text.
    """

    # -----------------------------
    # Appel Azure OpenAI
    # -----------------------------
    try:
        response = client.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        output_text = response.choices[0].message.content.strip()

        extracted_data = json.loads(output_text)

    except json.JSONDecodeError:
        return Response(
            {"error": "JSON invalide retourné par l'IA"},
            status=500
        )
    except Exception as e:
        return Response(
            {"error": f"Erreur OpenAI : {e}"},
            status=500
        )

    # -----------------------------
    # Récupérer numéro facture
    # -----------------------------
    numero_facture = None
    for field in extracted_data.get("fields", []):
        if field.get("label") == "Numéro de facture":
            numero_facture = field.get("value")
            break

    # -----------------------------
    # Vérification duplication
    # -----------------------------
    if facture_deja_liee_au_mouvement(numero_facture, mouvement_id):
        return Response(
            {
                "error": (
                    "⚠️❌ Cette facture est déjà liée à cette transaction. "
                    "Vous ne pouvez pas l'ajouter deux fois."
                )
            },
            status=409
        )

    # -----------------------------
    # OK → retourner extraction
    # -----------------------------
    return Response({
        "result": extracted_data,
        "mouvement_id": mouvement_id
    })
