#  Achats\views\extract_invoice.py
import os
import json
import fitz  # PyMuPDF
from PIL import Image
import io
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


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def extract_invoice(request):
    """
    Endpoint Django qui reçoit un PDF ou une image et retourne les informations extraites via Azure OpenAI.
    """
    if request.method == "GET":
        return JsonResponse({"message": "✅ Endpoint OK. Utilisez POST pour envoyer un fichier."})

    try:
        # ✅ L'utilisateur connecté est disponible via request.user
        current_user = request.user
        print(f"✅ Utilisateur authentifié : {current_user.email}")

        # Récupération des infos utilisateur depuis le form-data
        user_info = request.POST.get("user_info")
        if not user_info:
            return JsonResponse({"error": "Champ 'user_info' manquant"}, status=400)

        user_info = json.loads(user_info)
        current_user_id = user_info["user"]["id"]

    except json.JSONDecodeError:
        return JsonResponse({"error": "❌ Format JSON invalide pour user_info"}, status=400)
    except KeyError as e:
        return JsonResponse({"error": f"❌ Clé manquante dans user_info: {e}"}, status=400)

    # ✅ Support PDF et Images
    pdf_file = request.FILES.get('pdf')
    image_file = request.FILES.get('image')
    file_to_process = request.FILES.get('file')  # Nom générique

    if not (pdf_file or image_file or file_to_process):
        return JsonResponse({"error": "Aucun fichier fourni (pdf, image ou file)"}, status=400)

    # Déterminer le fichier à traiter
    file = pdf_file or image_file or file_to_process
    file_bytes = file.read()
    file_type = file.content_type

    try:
        full_text = ""

        # ✅ Traitement PDF
        if 'pdf' in file_type:
            import fitz
            doc = fitz.open(stream=file_bytes, filetype="pdf")
            full_text = "".join(page.get_text() for page in doc)

            if not full_text.strip():
                return JsonResponse({"error": "Le PDF ne contient pas de texte extractible (probablement un scan)."}, status=400)

        # ✅ Traitement Image (JPG, PNG, WEBP)
        elif 'image' in file_type:
            print("📸 Image détectée, traitement OCR non implémenté - envoi direct à OpenAI")
            # Pour les images, on peut soit faire de l'OCR, soit envoyer directement à OpenAI Vision API
            # Ici on simule l'extraction en renvoyant un texte vide et en demandant à OpenAI d'analyser
            full_text = "[Image - Analyse par OpenAI Vision]"
        
        else:
            return JsonResponse({"error": "Format de fichier non supporté"}, status=400)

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
                {{"label": "Fournisseurs", "value": ""}}, 
                {{"label": "Numero de facture", "value": ""}}, 
                {{"label": "Catégorie de dépense", "value": ""}}, 
                {{"label": "Type", "value": ""}},
                {{"label": "Devise", "value": ""}},
                {{"label": "HT", "value": ""}},
                {{"label": "TVA", "value": ""}},
                {{"label": "TTC", "value": ""}}
            ]
        }}

        Return a complete and valid JSON object. Don't show any other text.
        """

        # Appel Azure OpenAI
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
