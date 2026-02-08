from django.db import connection
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from django.views.decorators.csrf import csrf_protect
from rest_framework.response import Response
from rest_framework import status 
from Entreprises.models import Entreprises 
from Utilisateurs.models import UtilisateursEntreprises ,Users
from django.http import JsonResponse
from django.db.models import Q



@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_users_by_entreprise(request):
    try:
        entreprise_nom = request.GET.get("entreprise_nom")
        entreprise_id = request.GET.get("entreprise_id")
        cabinet_nom = request.GET.get("cabinet_nom")  # NEW: Chercher par nom du cabinet

        if not entreprise_id and not entreprise_nom and not cabinet_nom:
            return JsonResponse({"success": False, "message": "Aucun paramètre spécifié"}, status=400)

        # 🔹 Fetch entreprise(s)
        entreprises = []
        
        if entreprise_id:
            # Cas 1: Recherche par ID direct
            entreprises = list(Entreprises.objects.filter(id=entreprise_id))
        elif cabinet_nom:
            # Cas 2: Recherche par nom du cabinet -> récupérer ses entreprises
            try:
                from cabinet.models import Cabinet
                cabinet = Cabinet.objects.filter(nom__icontains=cabinet_nom).first()
                if cabinet:
                    entreprises = list(cabinet.entreprises.all())
            except Exception as e:
                print(f"⚠️ Erreur recherche cabinet: {e}")
        
        if not entreprises and entreprise_nom:
            # Cas 3: Recherche par nom de l'entreprise (fallback)
            entreprises = list(Entreprises.objects.filter(nom__icontains=entreprise_nom))
        
        if not entreprises:
            return JsonResponse({"success": False, "message": "Aucune entreprise trouvée"}, status=404)

        # 🔹 Fetch users linked to these entreprises (avoid duplicates)
        users_dict = {}  # Key: user.id, Value: user data
        
        for entreprise in entreprises:
            users_qs = Users.objects.filter(
                Q(entreprise_id=entreprise.id) |
                Q(id__in=UtilisateursEntreprises.objects.filter(entreprise_id=entreprise.id).values_list('user_id', flat=True))
            ).distinct()

            for user in users_qs:
                uid = user.id
                
                # Si l'utilisateur existe déjà dans le dict, fusionner les rôles
                if uid in users_dict:
                    # Ajouter les rôles de cette entreprise aux rôles existants
                    ue_roles = UtilisateursEntreprises.objects.filter(user_id=uid, entreprise_id=entreprise.id)
                    for ue in ue_roles:
                        if ue.role_local:
                            new_roles = [r.strip() for r in ue.role_local.split(",")]
                            users_dict[uid]["roles"].extend(new_roles)
                    users_dict[uid]["roles"] = list(set(users_dict[uid]["roles"]))  # Dédupliquer
                else:
                    # Nouveau utilisateur
                    ue_roles = UtilisateursEntreprises.objects.filter(user_id=uid, entreprise_id=entreprise.id)
                    roles_list = []
                    for ue in ue_roles:
                        if ue.role_local:
                            roles_list.extend([r.strip() for r in ue.role_local.split(",")])
                    roles_list = list(set(roles_list))
                    
                    users_dict[uid] = {
                        "id": str(uid),
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "email": user.email,
                        "entreprise_id": entreprise.id,
                        "entreprise_nom": entreprise.nom,
                        "roles": roles_list,
                    }
        
        # Convertir le dict en liste
        users_list = list(users_dict.values())

        return JsonResponse({"success": True, "data": users_list}, status=200)

    except Exception as e:
        print("❌ Erreur récupération utilisateurs :", e)
        return JsonResponse({"success": False, "message": "Erreur serveur"}, status=500)