"""
Tâches Celery pour le module Cabinet
"""
from celery_config import app as celery_app
from datetime import date
from django.core.mail import send_mail
from django.conf import settings
from cabinet.models import DossierClient
from Entreprises.models import Entreprises
from Utilisateurs.models.UtilisateursEntreprises import UtilisateursEntreprises as UtilisateurEntreprise
from Utilisateurs.models.Users import Users as User

# ─── Valeurs autorisées par la contrainte CHECK de la table ──────────────────
VALID_PERIODICITE_TVA = {"mensuelle", "trimestrielle"}
VALID_TYPE_IMPOT      = {"IS", "IR"}


def _sanitize_dossier_fields(dossier_data: dict) -> dict:
    """
    Nettoie periodicite_tva et type_impot :
      - valeur dans l'ensemble autorisé  → on la garde
      - valeur absente / None / ""       → on met None  (champ nullable)
      - valeur inconnue (ex "annuelle")  → on met None + on log un avertissement
    """
    periodicite = dossier_data.get("periodicite_tva")
    if periodicite and periodicite not in VALID_PERIODICITE_TVA:
        print(
            f"⚠️ periodicite_tva invalide reçue: '{periodicite}' "
            f"(autorisé: {VALID_PERIODICITE_TVA}) → mise à None"
        )
        dossier_data["periodicite_tva"] = None
    elif not periodicite:
        dossier_data["periodicite_tva"] = None

    type_impot = dossier_data.get("type_impot")
    if type_impot and type_impot not in VALID_TYPE_IMPOT:
        print(
            f"⚠️ type_impot invalide reçu: '{type_impot}' "
            f"(autorisé: {VALID_TYPE_IMPOT}) → mise à None"
        )
        dossier_data["type_impot"] = None
    elif not type_impot:
        dossier_data["type_impot"] = None

    return dossier_data


@celery_app.task(bind=True, name='cabinet.create_entreprise_async')
def create_entreprise_async(self, cabinet_id, entreprise_data, dossier_data, responsable_id, envoyer_invitation=False):
    """
    ✅ Tâche asynchrone pour créer le dossier client d'une entreprise
    L'entreprise est déjà créée par le ViewSet/Serializer
    """
    try:
        nom_entreprise = entreprise_data.get('nom')
        print(f"📦 Traitement de l'entreprise: {nom_entreprise}")
        
        # Chercher l'entreprise créée (elle est déjà créée par le serializer)
        entreprise = Entreprises.objects.filter(nom=nom_entreprise, cabinet_id=cabinet_id).first()
        
        if not entreprise:
            cabinet_id_from_data = entreprise_data.pop('cabinet_id', None)
            entreprise = Entreprises.objects.create(
                **entreprise_data,
                cabinet_id=cabinet_id_from_data or cabinet_id
            )
            print(f"✅ Entreprise créée: {entreprise.id}")
        else:
            print(f"✅ Entreprise trouvée: {entreprise.id}")
        
        # ── Récupérer l'instance du cabinet ──────────────────────────────────
        from cabinet.models import Cabinet
        try:
            cabinet_instance = Cabinet.objects.get(id=cabinet_id)
        except Cabinet.DoesNotExist:
            raise Exception(f"Cabinet avec id={cabinet_id} introuvable")

        # ── Valider / nettoyer les champs AVANT l'INSERT ─────────────────────
        dossier_data = _sanitize_dossier_fields(dossier_data)
        print(f"📋 dossier_data après validation: {dossier_data}")

        dossier_data_final = {
            'cabinet':          cabinet_instance,
            'entreprise':       entreprise,
            'periode':          dossier_data.get("periode"),
            'exercice_debut':   dossier_data.get("exercice_debut") or date(date.today().year, 1, 1),
            'exercice_fin':     dossier_data.get("exercice_fin")   or date(date.today().year, 12, 31),
            'type_impot':       dossier_data.get("type_impot"),          # None si invalide
            'periodicite_tva':  dossier_data.get("periodicite_tva"),     # None si invalide
            'responsable_id':   responsable_id,
        }

        # Créer le dossier client
        dossier = DossierClient.objects.create(**dossier_data_final)
        print(f"✅ Dossier client créé: {dossier.id}")
        
        # Assigner le responsable s'il existe
        if responsable_id:
            try:
                UtilisateurEntreprise.objects.get_or_create(
                    user_id=responsable_id,
                    entreprise=entreprise,
                    defaults={'role_local': 'Admin,Comptables'}
                )
                print(f"✅ Responsable assigné: {responsable_id}")
            except Exception as e:
                print(f"⚠️ Erreur lors de l'assignation du responsable: {e}")
        
        # Envoyer l'email d'invitation si demandé
        if envoyer_invitation:
            try:
                email_client = entreprise_data.get('email')
                nom_client   = entreprise_data.get('nom')
                try:
                    cabinet      = Cabinet.objects.get(id=cabinet_id)
                    cabinet_name = cabinet.nom
                except Cabinet.DoesNotExist:
                    cabinet_name = "Notre Cabinet"
                
                send_mail(
                    f"Invitation - {cabinet_name}",
                    f"Bonjour {nom_client},\n\nVous avez été invité à rejoindre {cabinet_name}.",
                    settings.DEFAULT_FROM_EMAIL,
                    [email_client],
                    fail_silently=True,
                )
                print(f"✅ Email d'invitation envoyé à: {email_client}")
            except Exception as e:
                print(f"⚠️ Erreur lors de l'envoi de l'email: {e}")
        
        return {
            'success': True,
            'entreprise_id': entreprise.id,
            'dossier_id': dossier.id,
            'message': f"Entreprise {entreprise.nom} créée avec succès"
        }
        
    except Exception as e:
        print(f"❌ Erreur lors de la création de l'entreprise tasks: {e}")
        return {
            'success': False,
            'error': str(e)
        }
