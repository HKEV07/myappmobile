from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def profile(request):
    from Auth.models import User  # Import différé pour éviter les boucles
    from Entreprises.models import Cabinet

    email = request.GET.get('email')
    user_data = None
    cabinet_data = None
    
    if email:
        try:
            user = User.objects.get(email=email)
            user_data = {
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'city': user.city,
                'role': user.role,
                'address': user.address,
                'created_at': user.created_at,
            }
            
            # 🔹 Récupérer le cabinet de l'utilisateur
            cabinet = Cabinet.objects.filter(users=user).first()
            if cabinet:
                cabinet_data = {
                    'id': cabinet.id,
                    'nom': cabinet.nom,
                    'denomination': cabinet.nom,  # Pour compatibilité avec le frontend
                }
                user_data['cabinet_id'] = cabinet.id
                user_data['denomination'] = cabinet.nom
                
        except User.DoesNotExist:
            user_data = None
    
    return JsonResponse({
        'success': True,
        'user': user_data,
        'cabinet': cabinet_data
    })

