# app/achats/views.py
import json
import re
import base64
from django.http import JsonResponse
from utils.azure_storage import storage_file
from utils.parse_amount import parse_amount
from Achats.services.insert_immobilisation import insert_immobilisation
from Achats.services.insert_achat import achats_insert
from Achats.services.categorie import get_categorie_id_by_libelle, get_compte_principal_by_categorie_id
from Achats.services.journal_utils import get_id_journal_by_libelle
from Achats.services.insert_ligne_facture import insert_ligne_facture
from Utilisateurs.services.utilisateurs_services import get_user_by_email
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from Banque.services.link_mouvements_and_invoices import link_between_movements_and_invoices
from Achats.tasks import process_achat_upload_task  # ✅ Import de la tâche Celery


@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def save_achats(request):
    """
    Route sécurisée pour sauvegarder une nouvelle facture achat ou modifier une existante.
    Adaptée pour Django avec support Celery pour upload asynchrone du PDF.
    """
    # Récupération des données JSON depuis form-data
    d = request.POST.get('data')
    print("📨 Données reçues dans 'data':", d)
    if not d:
        return JsonResponse({"error": "❌ Aucune donnée JSON reçue dans 'data'"}, status=400)

    try:
        da = json.loads(d)
    except json.JSONDecodeError:
        return JsonResponse({"error": "❌ Format JSON invalide"}, status=400)

    user_info = da.get('user_info')
    is_editing = da.get('isEditing', False)
    
    print(f"📥 User information : {user_info}")
    print(f"🔄 Mode édition : {is_editing}")

    try:
        try:
            current_user_id = user_info["user"]["id"]
            current_user_a = user_info["user"]["denomination"]
            current_user_email = user_info["user"]["email"]
            print(f"✅ ID utilisateur: {current_user_id}")
        except (KeyError, TypeError) as e:
            return JsonResponse({"error": f"❌ Clé manquante dans user_info: {e}"}, status=400)

        # Gestion du PDF (optionnel pour modification)
        id_doc = None
        pdf_file = request.FILES.get('pdf')
        filename = request.POST.get("FileName")

        if pdf_file:
            print(f"📄 Fichier PDF reçu : {pdf_file.name}, Taille: {pdf_file.size} bytes")
            # ✅ NE PAS uploader immédiatement, Celery le fera
            print("⏳ Upload PDF sera délégué à Celery pour affichage en temps réel")
        elif not is_editing:
            return JsonResponse({'error': 'Un fichier PDF est requis pour une nouvelle facture'}, status=400)
        else:
            print("📝 Modification sans nouveau PDF - conservation de l'ancien")

        # Validation des champs requis
        required_fields = ['dateFacture', 'fournisseur', 'categorieDepense', 'type', 'devise']
        missing_fields = [field for field in required_fields if not da.get(field) or str(da.get(field)).strip() == '']
        if missing_fields:
            return JsonResponse({'error': f'Les champs suivants sont requis : {", ".join(missing_fields)}'}, status=400)

        def parse_amount(value):
            try:
                if not value:
                    return 0.0
                cleaned = re.sub(r'[^\d,.-]', '', str(value))
                cleaned = cleaned.replace(',', '.')
                return float(cleaned)
            except (ValueError, TypeError):
                return 0.0

        # Déterminer id_journal dynamiquement selon le libellé
        libelle_journal = da.get('type') or "ACHAT"
        entreprise_id = da.get('entreprise_id')
        id_journal = get_id_journal_by_libelle(libelle_journal, entreprise_id)
        print(f"✅ ID journal trouvé pour libellé '{libelle_journal}': {id_journal}")
       
        # Récupération id catégorie
        categorie = da.get('categorieDepense')
        print(f"🔍 Catégorie dépense reçue : {categorie}")
        entreprise_id = request.POST.get("entreprise_id")
        print("Entreprise id:", entreprise_id)
        categorie_id = get_categorie_id_by_libelle(categorie, entreprise_id)
        print(f"✅ Catégorie ID trouvée : {categorie_id}")
        compte_principal = get_compte_principal_by_categorie_id(categorie_id)

        # Préparation des données pour insertion
        facture_data = {
            'date': da.get('date', ''),
            'taille': da.get('taille', ''),
            'date_facture': da.get('dateFacture'),
            'fournisseur': da.get('fournisseur'),
            'categorie_depense': da.get('categorieDepense'),
            'numero_facture': da.get('numero_facture'),
            'type': da.get('type'),
            'devise': da.get('devise'),
            'ht': parse_amount(da.get('ht')),
            'tva': parse_amount(da.get('tva')),
            'ttc': parse_amount(da.get('ttc')),
            'id_journal': id_journal,
            'categorie_id': categorie_id,
            'is_editing': is_editing
        }

        if id_doc is not None:
            facture_data['id_doc'] = id_doc

        print(f"📦 Données préparées pour insertion : {facture_data}")

        # Insertion ou mise à jour
        res = achats_insert(facture_data, entreprise_id)
        
        # ✅ Vérifier si la facture existe déjà
        if isinstance(res, dict) and res.get("status") == "exists":
            print("⚠️ Facture déjà existante détectée")
            return JsonResponse({
                "success": False,
                "exists": True,
                "message": res.get("message", "Cette facture existe déjà.")
            }, status=200)

        # Génération facture_infos
        ht = facture_data.get('ht', 0.0)
        tva = facture_data.get('tva', 0.0)
        ttc = facture_data.get('ttc', 0.0)
        taux_tva = f"{(tva/ht*100):.2f} %" if ht and tva else "0 %"

        facture_infos = {
            "compte": f"{compte_principal}-{categorie}",
            "description": categorie,
            "montant_ht": ht,
            "taux_tva": taux_tva,
            "montant_ttc": ttc
        }

        id_facture = res.get("facture_id")

        # Vérification catégorie immobilisation
        keywords = ["immobilisation", "immobilas", "immobili"]
        if any(k.lower() in categorie.lower() for k in keywords):
            print("🧱 Catégorie détectée comme immobilisation.")
            insert_immobilisation(
                facture_id=id_facture,
                libelle=categorie,
                compte_immobilisation=compte_principal
            )
        else:
            print("🟡 Catégorie non liée à une immobilisation, aucune insertion.")

        # Ajout ligne facture
        insert_ligne_facture(id_facture, facture_infos)

        # Liaison mouvements et factures
        print("🔗 Liaison mouvements et factures via IA...")
        query = link_between_movements_and_invoices(entreprise_id)
        print("✅ Liaison terminée.")
        print(f"Requête générée pour {current_user_email}: {query}")

        # ✅ NOUVEAU : Déléguer l'upload PDF à Celery pour affichage en temps réel
        task_id = None
        try:
            if pdf_file:
                # Encoder le PDF en base64 pour l'envoyer à Celery
                pdf_file.seek(0)
                pdf_bytes = pdf_file.read()
                pdf_b64 = base64.b64encode(pdf_bytes).decode('utf-8')
                original_filename = filename or pdf_file.name
                
                # Lancer la tâche Celery
                async_result = process_achat_upload_task.delay(
                    id_facture,           # ID de la facture créée
                    original_filename,     # Nom du fichier
                    pdf_b64,              # PDF encodé en base64
                    current_user_id,      # ID utilisateur
                    entreprise_id         # ID entreprise
                )
                task_id = async_result.id
                print(f"🎯 Tâche Celery lancée pour Achats: {task_id}")
        except Exception as e:
            print(f"⚠️ Échec lancement tâche Celery: {e}")
            # Ne pas bloquer l'insertion si Celery échoue
            # L'utilisateur pourra toujours uploader manuellement

        # ✅ Retourner le task_id au frontend
        return JsonResponse({
            "message": "Données sauvegardées avec succès",
            "facture": facture_data,
            "exists": False,
            "res": res,
            "user": current_user_email,
            "mode": "modification" if is_editing else "création",
            "pdf_task_id": task_id  # ✅ ID de la tâche Celery
        }, status=200)

    except Exception as e:
        print(f"❌ Erreur dans la route save_achats : {e}")
        return JsonResponse({'error': f'Erreur interne du serveur: {str(e)}'}, status=500)
