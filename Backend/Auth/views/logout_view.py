from rest_framework.decorators import api_view
from django.http import JsonResponse
from django.contrib.auth import logout


@api_view(['POST', 'GET'])
def logout_view(request):
    # Use Django logout to clear session and auth
    logout(request)

    response = JsonResponse({"message": "Déconnecté avec succès."}, status=200)

    # Supprime les cookies (access + refresh + sessionid)
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    response.delete_cookie("sessionid")

    return response
