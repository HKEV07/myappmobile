# myapp/api/get_sas_url.py

from rest_framework.views import APIView
from rest_framework import status, permissions, authentication

from rest_framework.response import Response
from rest_framework import status

from utils.generate_corrected_sas_token import generate_corrected_sas_token


class GenerateSasUrlAPIView(APIView):
    """
    Génère une SAS URL depuis un blob_path envoyé par le frontend.
    POST JSON attendu :
    {
        "blob_path": "folder/subfolder/filename.pdf"
    }
    """
    # 🔐 Active SessionAuthentication + force IsAuthenticated
    authentication_classes = [authentication.SessionAuthentication]
    permission_classes = [permissions.IsAuthenticated]    

    def post(self, request):
        data = request.data

        if "blob_path" not in data:
            return Response(
                {"error": "blob_path manquant"},
                status=status.HTTP_400_BAD_REQUEST
            )

        blob_path = data["blob_path"]
        print(f"📥 Reçu blob_path : {blob_path}")

        sas_url = generate_corrected_sas_token(blob_path)

        print("url de sas token est :", sas_url)

        if not sas_url:
            return Response(
                {"error": "Erreur génération SAS"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        return Response({"sas_url": sas_url}, status=200)
