from Utilisateurs.models.Users import Users
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

# API endpoint to check if an email is already used
@api_view(["GET"])
def check_email(request):
    email = request.GET.get("email")
    if not email:
        return Response({"exists": False, "error": "Email manquant"}, status=status.HTTP_400_BAD_REQUEST)
    
    # ✅ CHANGE: Vérifier dans la table Users au lieu de Django User
    from Utilisateurs.models.Users import Users
    email_lower = email.strip().lower()
    exists = Users.objects.filter(email=email_lower).exists()
    return Response({"exists": exists})


# API endpoint to check if a company name is already used
@api_view(["POST"])
def check_company_name(request):
    company_name = request.data.get("company_name", "").strip()
    if not company_name:
        return Response({"available": True})
    
    from Entreprises.models import Entreprises
    exists = Entreprises.objects.filter(nom__iexact=company_name).exists()
    return Response({"available": not exists})


import re
import random
from threading import Thread
import logging
import sys
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from django.views.decorators.csrf import csrf_protect
from Utilisateurs.services.assign_user_to_entreprise_with_role import assign_user_to_entreprise_with_role
from Entreprises.services.insert_entreprise import insert_entreprise
from Entreprises.services.get_entreprise_by_nom import get_entreprise_by_nom
from Entreprises.services.create_exercice_for_entreprise import create_exercice_for_entreprise
from Entreprises.services.setup_new_entreprise import setup_new_entreprise
from Utilisateurs.services.insert_user import insert_user
from Utilisateurs.utils.email_sender import send_validation_email, send_welcome_email
from django.contrib.auth.models import User
from django.utils import timezone

# Configuration du logger
logging.basicConfig(
    stream=sys.stdout,
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    encoding='utf-8'
)

logger = logging.getLogger('utilisateurs.views')

EMAIL_REGEX = r"[^@]+@[^@]+\.[^@]+"

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
def register(request):
    data = request.data
    logger.info(f"=== DÉBUT ENREGISTREMENT ===")
    logger.info(f"[ROUTE] /api/register - Données brutes: {dict(data)}")
    print("\n" + "=" * 80)
    print("[ROUTE] /api/register - Données reçues:")
    for key, value in data.items():
        print(f"  {key}: {value if value else '(EMPTY)'}")
    print("=" * 80 + "\n")

    # Mapper les clés du frontend vers le backend
    mapped_data = {
        'firstName': data.get('first_name', ''),
        'lastName': data.get('last_name', ''),
        'email': data.get('email', ''),
        'password': data.get('password', ''),
        'confirmPassword': data.get('password', ''),
        'phone': data.get('phone', ''),
        'city': data.get('city', ''),
        'workspace': data.get('workspace', ''),
        'denomination': data.get('company_name', ''),
        'address': data.get('address', ''),
        'legalForm': data.get('legal_form', ''),
        'identificationNumber': data.get('identification_number', ''),
        'creationDate': data.get('creation_date', ''),
        'country': data.get('country', ''),
        'formula': data.get('formula', ''),
        'cabinet_id_from_token': data.get('cabinet_id_from_token'),  # 🔥 NOUVEAU
    }

    # Valider seulement les champs réellement obligatoires
    required_fields = [
        "firstName", "lastName", "email", "password", "confirmPassword",
        "city", "denomination", "address", "phone"
    ]

    if not all(mapped_data.get(field) for field in required_fields):
        missing_fields = [f for f in required_fields if not mapped_data.get(f)]
        logger.error(f"Champs obligatoires manquants: {missing_fields}")
        logger.error(f"Champs reçus du frontend: {list(data.keys())}")
        logger.error(f"Mapped data: {mapped_data}")
        print(f"\n❌ ERREUR: Champs manquants: {missing_fields}")
        return Response(
            {"success": False, "error": f"Champs obligatoires manquants: {', '.join(missing_fields)}"},
            status=status.HTTP_400_BAD_REQUEST
        )

    if not re.match(EMAIL_REGEX, mapped_data["email"]):
        logger.error(f"Email invalide: {mapped_data['email']}")
        return Response(
            {"success": False, "error": "Adresse email invalide."},
            status=status.HTTP_400_BAD_REQUEST
        )

    if mapped_data["password"] != mapped_data["confirmPassword"]:
        logger.error(f"Les mots de passe ne correspondent pas")
        return Response(
            {"success": False, "error": "Les mots de passe ne correspondent pas."},
            status=status.HTTP_400_BAD_REQUEST
        )

    # Vérifier si l'utilisateur existe déjà (modèle custom Users)
    from Utilisateurs.models import Users
    clean_email = mapped_data['email'].strip().lower()
    if Users.objects.filter(email=clean_email).exists():
        logger.error(f"Un utilisateur avec l'email {clean_email} existe déjà.")
        return Response(
            {"success": False, "error": "Un utilisateur avec cet email existe déjà.", "field": "email"},
            status=status.HTTP_409_CONFLICT
        )
    print(f"email trouvé: {clean_email}")
    mapped_data['email'] = clean_email
    print(f"Email nettoyé: {mapped_data['email']}")

    # Si offre cabinet, stocker dans la table Cabinet, sinon dans Entreprises
    try:
        if mapped_data.get('formula', '').lower() == 'cabinet':
            # --- CABINET ---
            from cabinet.models import Cabinet
            
            # 🔥 NOUVEAU: Vérifier si cabinet_id_from_token est fourni
            cabinet_id_from_token = mapped_data.get('cabinet_id_from_token')
            
            if cabinet_id_from_token:
                # 🎯 CAS 1: Cabinet existe déjà (inscription via lien d'invitation)
                logger.info(f"🔗 Cabinet ID depuis token: {cabinet_id_from_token}")
                
                try:
                    cabinet_obj = Cabinet.objects.get(id=cabinet_id_from_token)
                    logger.info(f"✅ Cabinet existant trouvé: {cabinet_obj.nom} (ID: {cabinet_obj.id})")
                    
                    # 🔥 Mise à jour du cabinet avec les nouvelles données
                    # (l'utilisateur peut avoir modifié certains champs)
                    updated_fields = []
                    
                    if mapped_data['email'] and mapped_data['email'] != cabinet_obj.email:
                        cabinet_obj.email = mapped_data['email']
                        updated_fields.append('email')
                    
                    if mapped_data['address'] and mapped_data['address'] != cabinet_obj.adresse:
                        cabinet_obj.adresse = mapped_data['address']
                        updated_fields.append('adresse')
                    
                    if mapped_data['city'] and mapped_data['city'] != cabinet_obj.ville:
                        cabinet_obj.ville = mapped_data['city']
                        updated_fields.append('ville')
                    
                    if mapped_data['country'] and mapped_data['country'] != cabinet_obj.pays:
                        cabinet_obj.pays = mapped_data['country']
                        updated_fields.append('pays')
                    
                    if mapped_data['phone'] and mapped_data['phone'] != cabinet_obj.telephone:
                        cabinet_obj.telephone = mapped_data['phone']
                        updated_fields.append('telephone')
                    
                    # Sauvegarder les modifications
                    if updated_fields:
                        cabinet_obj.save()
                        logger.info(f"🔄 Cabinet mis à jour: {', '.join(updated_fields)}")
                    else:
                        logger.info(f"ℹ️  Aucune modification nécessaire sur le cabinet")
                    
                except Cabinet.DoesNotExist:
                    logger.error(f"❌ Cabinet ID {cabinet_id_from_token} non trouvé")
                    return Response(
                        {"success": False, "error": "Cabinet non trouvé. Le lien d'invitation est peut-être invalide."},
                        status=status.HTTP_404_NOT_FOUND
                    )
            
            else:
                # 🎯 CAS 2: Nouveau cabinet (inscription directe sans invitation)
                logger.info(f"🆕 Création d'un nouveau cabinet")
                
                # Vérifier si le cabinet existe déjà par nom ou email
                cabinet_exists = Cabinet.objects.filter(
                    nom=mapped_data['denomination']
                ).exists() or Cabinet.objects.filter(
                    email=mapped_data['email']
                ).exists()
                
                if cabinet_exists:
                    logger.error(f"Un cabinet avec ce nom ou email existe déjà.")
                    return Response(
                        {"success": False, "error": "Un cabinet avec ce nom ou email existe déjà.", "field": "company_name"},
                        status=status.HTTP_409_CONFLICT
                    )
                
                # Créer le nouveau cabinet
                cabinet_obj = Cabinet.objects.create(
                    nom=mapped_data['denomination'],
                    email=mapped_data['email'],
                    telephone=mapped_data['phone'],
                    adresse=mapped_data['address'],
                    ville=mapped_data['city'],
                    pays=mapped_data['country'],
                    actif=True
                )
                logger.info(f"✅ Nouveau cabinet créé: {cabinet_obj.nom} (ID: {cabinet_obj.id})")
            
            # 🔥 Ajouter cabinet_id dans mapped_data
            mapped_data['cabinet_id'] = cabinet_obj.id
            logger.info(f"📋 cabinet_id ajouté dans mapped_data: {cabinet_obj.id}")
            
            # Créer l'utilisateur
            user_id = insert_user(mapped_data, None)
            logger.debug(f"User créé avec ID: {user_id}")
            
            if user_id:
                # Vérifier si l'utilisateur existe déjà
                existing_user = Users.objects.filter(email=mapped_data['email']).first()
                
                if existing_user:
                    logger.info(f"Utilisateur existant trouvé avec l'email {mapped_data['email']}. Mise à jour en cours.")
                    existing_user.cabinet_id = cabinet_obj.id
                    existing_user.fonction = 'Fondateur'
                    existing_user.role = 'admin'
                    existing_user.actif = True
                    existing_user.save()
                    logger.info(f"✅ Utilisateur mis à jour avec succès : {existing_user.email}")
                else:
                    logger.info(f"Aucun utilisateur existant trouvé. Création d'un nouvel utilisateur.")
                    # Ajouter l'utilisateur comme collaborateur par défaut dans la table Users
                    Users.objects.create(
                        first_name=mapped_data['firstName'],
                        last_name=mapped_data['lastName'],
                        email=mapped_data['email'],
                        phone=mapped_data['phone'],
                        password=mapped_data['password'],
                        company_name=mapped_data['denomination'],
                        city=mapped_data['city'],
                        created_at=timezone.now(),
                        workspace=mapped_data.get('workspace', ''),
                        role='admin',
                        address=mapped_data['address'],
                        cabinet_id=cabinet_obj.id,
                        fonction='Admin',
                        actif=True
                    )
                    logger.info(f"✅ Nouvel utilisateur créé: {mapped_data['email']}")
                
                # Email de validation
                try:
                    from Utilisateurs.models.email_verification import EmailVerificationCode
                    email_verification_obj = EmailVerificationCode.create_code(mapped_data['email'], validity_minutes=15)
                    verification_code = email_verification_obj.code
                    logger.info(f"Code de vérification créé et stocké en BDD: {verification_code}")
                except Exception as e:
                    logger.error(f"Erreur création code BDD: {str(e)}", exc_info=True)
                    verification_code = str(random.randint(100000, 999999))
                    logger.info(f"Code aléatoire généré en fallback: {verification_code}")
                
                try:
                    logger.info(f"📧 Envoi email de vérification à {mapped_data['email']}")
                    send_validation_email(mapped_data['email'], verification_code)
                    logger.info(f"✅ Email de vérification envoyé")
                except Exception as e:
                    logger.error(f"⚠️ Erreur envoi email: {str(e)}", exc_info=True)
                
                return Response(
                    {
                        "success": True,
                        "message": "Cabinet enregistré avec succès.",
                        "user_id": user_id,
                        "cabinet_id": cabinet_obj.id,
                        "company_name": mapped_data["denomination"],
                        "workspace": mapped_data.get("workspace", ""),
                        "redirect_to": "cabinet",
                        "updated_from_invitation": bool(cabinet_id_from_token)  # 🔥 Indicateur
                    },
                    status=status.HTTP_200_OK
                )
            else:
                logger.error(f"Impossible de créer l'utilisateur pour le cabinet")
                return Response(
                    {"success": False, "error": "Impossible de créer l'utilisateur pour le cabinet."},
                    status=status.HTTP_409_CONFLICT
                )
        else:
            # --- ENTREPRISE ---
            from Entreprises.models import Entreprises
            if mapped_data['denomination'] and Entreprises.objects.filter(nom__iexact=mapped_data['denomination']).exists():
                logger.error(f"Une entreprise avec le nom {mapped_data['denomination']} existe déjà.")
                return Response(
                    {"success": False, "error": "Une entreprise avec ce nom existe déjà.", "field": "company_name"},
                    status=status.HTTP_409_CONFLICT
                )
            logger.info(f"Vérification si l'entreprise existe déjà: {mapped_data['denomination']}")
            existing_entreprise_id = get_entreprise_by_nom(mapped_data["denomination"])
            logger.debug(f"🟦 Nom reçu : {mapped_data['denomination']}")
            logger.debug(f"🟩 Existe déjà ID : {existing_entreprise_id}")
            if existing_entreprise_id:
                logger.warning(f"L'entreprise {mapped_data['denomination']} existe déjà")
                return Response(
                    {"success": False, "error": "Cette entreprise existe déjà."},
                    status=status.HTTP_409_CONFLICT
                )
            logger.info(f"Création de l'entreprise: {mapped_data['denomination']}")
            entreprise_result = insert_entreprise(mapped_data)
            logger.debug(f"Résultat de insert_entreprise: {entreprise_result}")
            if isinstance(entreprise_result, dict) and entreprise_result.get("error"):
                logger.error(f"Erreur lors de insert_entreprise: {entreprise_result['error']}")
                return Response(
                    {"success": False, "error": entreprise_result["error"]},
                    status=status.HTTP_409_CONFLICT
                )
            entreprise_id = entreprise_result
            if not entreprise_id:
                logger.error("Erreur: entreprise_id est None après insert_entreprise")
                return Response(
                    {"success": False, "error": "Erreur lors de la création de l'entreprise."},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )
            logger.info(f"Entreprise créée avec succès. ID: {entreprise_id}")
            create_exercice_for_entreprise(entreprise_id)
            Thread(target=setup_new_entreprise, args=(entreprise_id,)).start()
            logger.info(f"Création de l'utilisateur pour {mapped_data['email']}")
            user_id = insert_user(mapped_data, entreprise_id)
            logger.debug(f"User créé avec ID: {user_id}")
            if user_id:
                assign_user_to_entreprise_with_role(user_id, entreprise_id, "admin")
                try:
                    from Utilisateurs.models.email_verification import EmailVerificationCode
                    email_verification_obj = EmailVerificationCode.create_code(mapped_data['email'], validity_minutes=15)
                    verification_code = email_verification_obj.code
                    logger.info(f"Code de vérification créé et stocké en BDD: {verification_code}")
                except Exception as e:
                    logger.error(f"Erreur création code BDD: {str(e)}", exc_info=True)
                    verification_code = str(random.randint(100000, 999999))
                    logger.info(f"Code aléatoire généré en fallback: {verification_code}")
                try:
                    logger.info(f"📧 Envoi email de vérification à {mapped_data['email']}")
                    send_validation_email(mapped_data['email'], verification_code)
                    logger.info(f"✅ Email de vérification envoyé")
                except Exception as e:
                    logger.error(f"⚠️ Erreur envoi email: {str(e)}", exc_info=True)
                return Response(
                    {
                        "success": True,
                        "message": "Utilisateur enregistré avec succès.",
                        "user_id": user_id,
                        "entreprise_id": entreprise_id,
                        "company_name": mapped_data["denomination"],
                        "workspace": mapped_data.get("workspace", ""),
                        "redirect_to": "dashboard"
                    },
                    status=status.HTTP_200_OK
                )
            else:
                logger.error(f"Impossible de créer l'utilisateur")
                return Response(
                    {"success": False, "error": "Cet utilisateur existe déjà."},
                    status=status.HTTP_409_CONFLICT
                )
    except Exception as e:
        logger.error(f"[EXCEPTION] Erreur d'insertion : {str(e)}", exc_info=True)
        print("[EXCEPTION] Erreur d'insertion :", e)
        return Response(
            {"success": False, "error": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )