import os
import json
import fitz  # PyMuPDF
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from openai import AzureOpenAI
from dotenv import load_dotenv
from rest_framework.decorators import api_view, authentication_classes, permission_classes

from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect

load_dotenv()

# ⚙️ Initialiser le client Azure OpenAI
api_key = os.getenv("AZURE_OPENAI_KEY")
endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
deployment_name = os.getenv("AZURE_OPENAI_DEPLOYMENT")

if not api_key or not endpoint or not deployment_name:
    raise RuntimeError("⚠️ Vérifie les variables d'environnement : AZURE_OPENAI_KEY, AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_DEPLOYMENT.")

client = AzureOpenAI(
    api_key=api_key,
    azure_endpoint=endpoint,
    api_version="2024-02-15-preview"
)


@api_view(['POST'])  # assuming this is a POST request; change if needed
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def extract_invoice_vente(request):
    """
    Endpoint Django qui reçoit un PDF cet retourne les informations extraites via Azure OpenAI.
    """
    if request.method == "GET":
        return JsonResponse({"message": "✅ Endpoint OK. Utilisez POST pour envoyer un PDF."})

    if request.method != "POST":
        return JsonResponse({"error": "Méthode non autorisée"}, status=405)

    try:
        # Récupération des infos utilisateur depuis le form-data
        current_user = request.user
        user_info = request.POST.get("user_info")
        if not user_info:
            return JsonResponse({"error": "Champ 'user_info' manquant"}, status=400)

        user_info = json.loads(user_info)
        current_user_id = user_info["user"]["id"]

        print(f"✅ ID utilisateur: {current_user_id}")

    except json.JSONDecodeError:
        return JsonResponse({"error": "❌ Format JSON invalide pour user_info"}, status=400)
    except KeyError as e:
        return JsonResponse({"error": f"❌ Clé manquante dans user_info: {e}"}, status=400)

    # Vérifier le fichier PDF
    if 'pdf' not in request.FILES and 'file' not in request.FILES:
        return JsonResponse({"error": "Aucun fichier PDF fourni"}, status=400)

    pdf_file = request.FILES['pdf'] if 'pdf' in request.FILES else request.FILES['file']
    pdf_bytes = pdf_file.read()

    try:
        # 🔍 Lecture du PDF
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        full_text = ""
        for page in doc:
            full_text += page.get_text()

        if not full_text.strip():
            return JsonResponse({"error": "Le PDF ne contient pas de texte extractible (probablement un scan)."}, status=400)

        # Prompt Azure OpenAI
        system_prompt = """
        You are a specialist in comprehending receipts and invoices.
        Input invoice text will be provided to you,
        and your task is to respond to questions based on the content.
        """

        user_prompt = f"""
        Here is the invoice text:

        {full_text}

        Extract all relevant invoice fields value as JSON:
        {{
            "fields": [
                {{"label": "Date de la facture", "value": ""}},
                {{"label": "Client", "value": ""}}, 
                {{"label": "Numero de facture", "value": ""}}, 
                {{"label": "Type", "value": ""}},
                {{"label": "Devise", "value": ""}},
                {{"label": "HT", "value": ""}},
                {{"label": "TVA", "value": ""}},
                {{"label": "TTC", "value": ""}}
            ]
        }}

        Return a complete and valid JSON object. Don't show any other text in the JsonResponse.
        If the returned JSON contains ```json or ```, remove them.
        """

        # 🚀 Appel API Azure
        completion = client.chat.completions.create(
            model=deployment_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        output_text = completion.choices[0].message.content.strip()

        return JsonResponse({
            "result": output_text,
            "user": current_user.email
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)
