"""
Endpoint pour la validation du token d'activation d'invitation cabinet
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
import base64
from datetime import datetime
import traceback

print("✅ Import du module validate_activation_token")


@api_view(['POST'])
@permission_classes([AllowAny])
def validate_activation_token(request):
    """
    Valide un token d'activation d'invitation cabinet
    Decode le token, vérifie sa validité, crée une session
    Retourne les infos du cabinet et les credentials de session
    """
    try:
        print(f"\n{'='*80}")
        print(f"🔐 VALIDATE ACTIVATION TOKEN")
        print(f"{'='*80}")
        
        token = request.data.get('token') or request.query_params.get('token')
        
        if not token:
            print("❌ Pas de token fourni")
            return Response({
                "success": False,
                "error": "Token manquant"
            }, status=400)
        
        print(f"Token reçu: {token[:20]}...")
        
        # 🔥 Décoder le token (format: base64(cabinet_id:devis_id:timestamp))
        try:
            decoded = base64.urlsafe_b64decode(token).decode()
            parts = decoded.split(':')
            
            if len(parts) < 2:
                raise ValueError("Format de token invalide")
            
            cabinet_id = int(parts[0])
            devis_id = int(parts[1])
            timestamp = int(parts[2]) if len(parts) > 2 else None
            
            print(f"✅ Token décodé: Cabinet={cabinet_id}, Devis={devis_id}, TS={timestamp}")
            
        except (ValueError, IndexError, base64.binascii.Error) as e:
            print(f"❌ Erreur décodage token: {e}")
            return Response({
                "success": False,
                "error": "Token invalide ou expiré"
            }, status=400)
        
        # 2️⃣ Vérifier que le devis existe et le token n'est pas utilisé
        from core.models.models_tables import Devis
        
        try:
            devis = Devis.objects.get(id=devis_id, activation_token=token)
        except Devis.DoesNotExist:
            print(f"❌ Devis {devis_id} non trouvé ou token invalide")
            return Response({
                "success": False,
                "error": "Devis non trouvé"
            }, status=404)
        
        # ⚠️ Vérifier que le token n'a pas déjà été utilisé
        if devis.token_used:
            print(f"⚠️ Token déjà utilisé pour ce devis")
            return Response({
                "success": False,
                "error": "Ce lien a déjà été utilisé. Veuillez vous connecter normalement.",
                "already_used": True
            }, status=401)
        
        # 3️⃣ Récupérer le cabinet
        from cabinet.models import Cabinet
        
        try:
            cabinet = Cabinet.objects.get(id=cabinet_id)
        except Cabinet.DoesNotExist:
            print(f"❌ Cabinet {cabinet_id} non trouvé")
            return Response({
                "success": False,
                "error": "Cabinet non trouvé"
            }, status=404)
        
        print(f"✅ Cabinet trouvé: {cabinet.nom}")
        
        # 4️⃣ Récupérer ou créer l'utilisateur du cabinet
        from Utilisateurs.models.Users import Users
        
        try:
            cabinet_user = Users.objects.get(cabinet=cabinet, role='admin')
            print(f"✅ Utilisateur cabinet existant: {cabinet_user.email}")
        except Users.DoesNotExist:
            print(f"⚠️ Aucun admin trouvé pour ce cabinet")
            return Response({
                "success": False,
                "error": "Aucun utilisateur administrateur trouvé pour ce cabinet"
            }, status=404)
        
        # 5️⃣ Marquer le token comme utilisé (pour une seule utilisation)
        devis.token_used = True
        devis.save()
        print(f"✅ Token marqué comme utilisé")
        
        # 6️⃣ Créer une session Django pour le frontend
        if hasattr(request, 'session'):
            request.session['user_id'] = cabinet_user.id
            request.session['cabinet_id'] = cabinet.id
            request.session['email'] = cabinet_user.email
            request.session.create()
            session_key = request.session.session_key
            print(f"✅ Session créée: {session_key}")
        
        # 7️⃣ Retourner les infos pour le frontend
        response_data = {
            "success": True,
            "message": "Token validé avec succès",
            "cabinet": {
                "id": cabinet.id,
                "nom": cabinet.nom,
                "email": cabinet.email,
                "telephone": cabinet.telephone,
                "adresse": cabinet.adresse,
            },
            "user": {
                "id": cabinet_user.id,
                "email": cabinet_user.email,
                "first_name": cabinet_user.first_name,
                "last_name": cabinet_user.last_name,
                "role": cabinet_user.role,
            },
            "devis": {
                "id": devis.id,
                "numero": devis.numero,
                "entreprise_id": devis.entreprise_0_id,
            },
            "redirect_url": "/cabinet/pending-mandates"
        }
        
        print(f"\n✅ Validation réussie")
        print(f"{'='*80}\n")
        
        return Response(response_data)
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        traceback.print_exc()
        print(f"{'='*80}\n")
        return Response({
            "success": False,
            "error": str(e)
        }, status=500)
