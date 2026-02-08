# Relives_bancaires/tasks.py
from celery import shared_task
from django.core.cache import cache
from django.db import transaction
import traceback
import os
from dotenv import load_dotenv

from utils.azure_storage import storage_file
from Relives_bancaires.services.generate_releve_sas_token import generate_corrected_sas_token
from core.models.models_tables import (
    Releve,
    MouvementsBancaires,
    EcrituresComptables,
    LignesEcritures,
    ComptesBancaires
)
from Utilisateurs.models import Users
from Entreprises.models import Entreprises

# Import de la tâche d'extraction du releve
from .tasks_extract_releve import extract_releve_task

load_dotenv()


@shared_task(bind=True, name='Relives_bancaires.tasks.process_releve_upload_task')
def process_releve_upload_task(self, pdf_filename, pdf_bytes_b64, user_id, entreprise_id, original_filename, releve_id=None):
    """
    Tâche Celery pour uploader le PDF du relevé bancaire vers Azure de manière asynchrone
    
    Args:
        self: instance de la tâche Celery
        pdf_filename: nom du fichier PDF (avec timestamp)
        pdf_bytes_b64: contenu du PDF encodé en base64
        user_id: ID de l'utilisateur
        entreprise_id: ID de l'entreprise
        original_filename: nom original du fichier
        releve_id: ID du relevé à mettre à jour (optionnel)
    """
    try:
        print(f"🚀 Démarrage upload Azure pour relevé: {pdf_filename}")
        print(f"👤 User ID: {user_id}, Entreprise ID: {entreprise_id}")
        if releve_id:
            print(f"🔑 Relevé ID à mettre à jour: {releve_id}")
        
        # Récupérer l'utilisateur et l'entreprise
        user = Users.objects.get(id=user_id)
        entreprise = Entreprises.objects.get(id=entreprise_id)
        
        # ⭐ Utiliser le nom de l'entreprise
        entreprise_name = getattr(entreprise, 'denomination', None) or \
                         getattr(entreprise, 'nom', None) or \
                         getattr(entreprise, 'name', None) or \
                         f"Entreprise_{entreprise_id}"
        
        print(f"🏢 Nom Entreprise pour stockage Azure: {entreprise_name}")
        
        # Décoder le PDF depuis base64
        import base64
        from io import BytesIO
        pdf_bytes = base64.b64decode(pdf_bytes_b64)
        pdf_file = BytesIO(pdf_bytes)
        pdf_file.name = pdf_filename
        
        # Upload vers Azure
        print(f"☁️ Upload vers Azure: {pdf_filename}")
        operation = "releves"
        
        print(f"🔄 Appel de storage_file pour l'upload avec entreprise: {entreprise_name}")
        id_doc = storage_file(
            pdf_filename,
            pdf_file,
            operation,
            entreprise_name,
            user_id
        )
        
        if not id_doc or isinstance(id_doc, tuple):
            raise Exception("Échec de l'upload Azure")
        
        # ⭐ Construire le blob_path avec le nom de l'entreprise
        blob_path = f"{entreprise_name.strip()}/{operation}/{pdf_filename}"
        
        print(f"📍 Blob path construit: {blob_path}")
        print(f"💾 Document uploadé - id_doc: {id_doc}")
        
        # ⭐ METTRE À JOUR LE RELEVÉ AVEC LE document_id
        if releve_id:
            try:
                releve = Releve.objects.get(id=releve_id)
                releve.document_id = id_doc
                releve.save()
                print(f"✅ Relevé {releve_id} mis à jour avec document_id: {id_doc}")
            except Releve.DoesNotExist:
                print(f"⚠️ Relevé {releve_id} introuvable pour mise à jour")
        
        # Générer le SAS token
        print(f"🔐 Génération du SAS token pour: {blob_path}")
        sas_url = generate_corrected_sas_token(blob_path)
        
        if not sas_url:
            print(f"❌ Échec SAS token pour le chemin: '{blob_path}'")
            raise Exception("Échec de la génération du SAS token")
        
        # Stocker l'URL dans le cache (24 heures)
        cache_key = f"releve_pdf_{pdf_filename}"
        cache.set(cache_key, sas_url, 86400)
        
        print(f"✅ PDF uploadé avec succès: {pdf_filename}")
        print(f"🔗 URL SAS générée et mise en cache")
        print(f"📂 Chemin Azure: {entreprise_name}/releves/{pdf_filename}")
        
        return {
            'success': True,
            'pdf_url': sas_url,
            'id_doc': id_doc,
            'blob_path': blob_path,
            'pdf_filename': pdf_filename,
            'entreprise_name': entreprise_name,
            'task_id': self.request.id
        }
        
    except Users.DoesNotExist:
        error_msg = f"Utilisateur {user_id} introuvable"
        print(f"❌ {error_msg}")
        return {'success': False, 'error': error_msg}
        
    except Entreprises.DoesNotExist:
        error_msg = f"Entreprise {entreprise_id} introuvable"
        print(f"❌ {error_msg}")
        return {'success': False, 'error': error_msg}
        
    except Exception as e:
        error_msg = f"Erreur upload PDF: {str(e)}"
        print(f"❌ {error_msg}")
        traceback.print_exc()
        return {'success': False, 'error': error_msg}


@shared_task(bind=True, name='Relives_bancaires.tasks.process_releve_delete_task')
@transaction.atomic
def process_releve_delete_task(self, releve_id, entreprise_id, user_email):
    """
    Tâche Celery pour supprimer un relevé bancaire et toutes ses données associées de manière asynchrone
    """
    try:
        print(f"🗑️ Démarrage suppression asynchrone du relevé ID: {releve_id}")
        print(f"👤 Utilisateur: {user_email}")
        print(f"🏢 Entreprise ID: {entreprise_id}")

        try:
            releve = Releve.objects.get(id=releve_id)
            print(f"✅ Relevé trouvé: {releve}")
        except Releve.DoesNotExist:
            error_msg = f"Relevé {releve_id} introuvable"
            print(f"❌ {error_msg}")
            return {
                'success': False,
                'error': error_msg,
                'releve_id': releve_id
            }

        compte = getattr(releve, "compte_bancaire", None)
        if compte:
            print(f"💳 Compte bancaire associé: {getattr(compte, 'nom_banque', 'N/A')}")
            if getattr(compte, 'entreprise_id', None) != entreprise_id:
                error_msg = f"Non autorisé: entreprise {getattr(compte, 'entreprise_id', None)} != {entreprise_id}"
                print(f"❌ {error_msg}")
                return {
                    'success': False,
                    'error': "Non autorisé à supprimer ce relevé",
                    'releve_id': releve_id
                }
        else:
            print("⚠️ Relevé sans compte bancaire associé — suppression autorisée")

        mouvements = MouvementsBancaires.objects.filter(releve_id=releve.id)
        mouvements_ids = list(mouvements.values_list("id", flat=True))
        mouvements_count = len(mouvements_ids)
        print(f"📊 Nombre de mouvements trouvés: {mouvements_count}")

        ecritures_count = 0
        lignes_count = 0

        # 1️⃣ Supprimer les paiements liés aux mouvements
        if mouvements_ids:
            from core.models.models_tables import PaiementsFactures
            paiements_deleted = PaiementsFactures.objects.filter(mouvement_bancaire__in=mouvements_ids).delete()
            print(f"✅ PaiementsFactures supprimés: {paiements_deleted[0]}")

            ecritures = EcrituresComptables.objects.filter(mouvement_id__in=mouvements_ids)
            ecritures_ids = list(ecritures.values_list("id", flat=True))
            ecritures_count = len(ecritures_ids)

            if ecritures_ids:
                print(f"📝 Suppression de {ecritures_count} écritures comptables")
                lignes_result = LignesEcritures.objects.filter(
                    id_ecriture__in=ecritures_ids
                ).delete()
                lignes_count = lignes_result[0] if lignes_result else 0
                print(f"✅ Lignes d'écritures supprimées: {lignes_count}")
                ecritures.delete()
                print(f"✅ Écritures comptables supprimées: {ecritures_count}")

        # Supprimer les mouvements bancaires
        if mouvements_count > 0:
            mouvements.delete()
            print(f"✅ Mouvements supprimés: {mouvements_count}")

        # Supprimer le relevé
        releve_intitule = str(releve)
        releve.delete()
        print(f"🎉 Relevé {releve_id} supprimé avec succès")

        # Nettoyer le cache PDF si besoin
        if hasattr(releve, 'fichier') and getattr(releve, 'fichier', None):
            cache_key = f"releve_pdf_{releve.fichier}"
            cache.delete(cache_key)
            print(f"🧹 Cache PDF nettoyé: {cache_key}")

        return {
            'success': True,
            'message': 'Relevé supprimé avec succès',
            'releve_id': releve_id,
            'releve_intitule': releve_intitule,
            'mouvements_supprimes': mouvements_count,
            'ecritures_supprimees': ecritures_count,
            'lignes_supprimees': lignes_count,
            'user': user_email,
            'task_id': self.request.id
        }

    except Exception as e:
        import traceback
        error_msg = f"Erreur lors de la suppression du relevé {releve_id}: {str(e)}"
        print(f"❌ {error_msg}")
        traceback.print_exc()
        return {
            'success': False,
            'error': error_msg,
            'releve_id': releve_id,
            'task_id': self.request.id
        }


@shared_task(bind=True, name='Relives_bancaires.tasks.process_releve_extraction_task')
def process_releve_extraction_task(self, pdf_filename, pdf_bytes, user_id, user_name, entreprise_id, original_filename):
    """
    ⭐ TÂCHE PRINCIPALE ASYNCHRONE:
    Extrait le relevé bancaire du PDF et l'insère en base de données.
    Celery gère tout cela en arrière-plan sans bloquer le frontend.
    
    Args:
        self: instance Celery (pour update_state)
        pdf_filename: nom du fichier avec timestamp
        pdf_bytes: contenu du PDF en bytes (pas base64)
        user_id: ID de l'utilisateur
        user_name: Nom de l'utilisateur
        entreprise_id: ID de l'entreprise
        original_filename: nom original du fichier
    """
    try:
        print(f"\n{'='*80}")
        print(f"🚀 DÉMARRAGE TÂCHE EXTRACTION - Task ID: {self.request.id}")
        print(f"📄 Fichier: {pdf_filename}")
        print(f"👤 User: {user_name} (ID: {user_id})")
        print(f"🏢 Entreprise ID: {entreprise_id}")
        print(f"{'='*80}\n")

        # Import local pour éviter les problèmes circulaires
        from Relives_bancaires.views.ocr_releves_bancaires import (
            extract_bank_statement_complete
        )

        # Étape 1: Extraction OCR (30% du traitement)
        self.update_state(state='PROGRESS', meta={
            'message': 'Extraction du texte du PDF...',
            'progress': 10
        })
        print("📖 Étape 1: Extraction du texte...")

        parsed_data = extract_bank_statement_complete(pdf_bytes, user_id)
        print(f"[DEBUG] Résultat extract_bank_statement_complete: {parsed_data}")
        if not parsed_data:
            print("[ERROR] extract_bank_statement_complete a retourné None ou vide !")
            return {
                'success': False,
                'error': 'Extraction OCR a échoué (aucune donnée retournée)',
                'exception_type': 'NoDataFromOCR'
            }
        if not parsed_data.get('transactions'):
            print(f"[ERROR] extract_bank_statement_complete a retourné aucune transaction ! bank_info={parsed_data.get('bank_info')}")
            return {
                'success': False,
                'error': 'Extraction OCR a échoué (aucune transaction détectée)',
                'exception_type': 'NoTransactionsFromOCR',
                'bank_info': parsed_data.get('bank_info')
            }

        self.update_state(state='PROGRESS', meta={
            'message': f'{len(parsed_data["transactions"])} transactions extraites',
            'progress': 50
        })

        # Étape 2: Insertion en base de données (50% -> 90%)
        self.update_state(state='PROGRESS', meta={
            'message': 'Insertion des données en base...',
            'progress': 60
        })
        print(f"💾 Étape 2: Insertion en base (bank_info: {parsed_data['bank_info']})")


        from Relives_bancaires.services import inserer_releve_complet, releves_insert

        result = inserer_releve_complet(
            bank_info=parsed_data['bank_info'],
            transactions=parsed_data['transactions'],
            entreprise_id=entreprise_id,
            document_id=None  # Sera rempli plus tard
        )
        print(f"[DEBUG] Résultat inserer_releve_complet: {result}")

        if result.get('duplicate'):
            print("[DEBUG] Relevé déjà existant, arrêt de la tâche.")
            return {
                'success': False,
                'error': 'Relevé déjà existant',
                'duplicate': True
            }

        releve_id = result.get('releve_id')
        if not releve_id:
            print("[ERROR] Échec insertion du relevé, aucun releve_id retourné !")
            return {
                'success': False,
                'error': 'Échec insertion du relevé (aucun ID retourné)',
                'duplicate': False
            }
        else:
            print(f"[DEBUG] Relevé créé avec ID: {releve_id}")

        # Insérer les mouvements bancaires
        self.update_state(state='PROGRESS', meta={
            'message': f'Insertion des {len(parsed_data["transactions"])} transactions...',
            'progress': 70
        })

        inserted_count = 0
        for transaction in parsed_data['transactions']:
            try:
                releve_data = {
                    "date_operation": transaction["date_operation"],
                    "montant": transaction["montant"],
                    "libelle": transaction["libelle"],
                    "sens": transaction["sens"],
                    "banque": parsed_data['bank_info'].get("banque"),
                    "iban": parsed_data['bank_info'].get("iban"),
                    "source_import": "OCR",
                    "user_id": user_id,
                    "entreprise_id": entreprise_id
                }
                mouvement_id = releves_insert(releve_data, entreprise_id, releve_id)
                if mouvement_id:
                    inserted_count += 1
            except Exception as e:
                print(f"⚠️ Erreur insertion transaction: {e}")

        # Étape 3: Upload Azure (90% -> 100%)
        self.update_state(state='PROGRESS', meta={
            'message': 'Upload du PDF vers Azure...',
            'progress': 85
        })
        print("☁️ Étape 3: Upload Azure...")

        import base64
        pdf_bytes_b64 = base64.b64encode(pdf_bytes).decode('utf-8')
        
        # Lancer la tâche d'upload Azure de manière asynchrone aussi
        upload_task = process_releve_upload_task.apply_async(args=[
            pdf_filename,
            pdf_bytes_b64,
            user_id,
            entreprise_id,
            original_filename,
            releve_id
        ])
        print(f"📤 Tâche upload lancée: {upload_task.id}")

        # Attendre le résultat de l'upload (max 30 secondes)
        try:
            upload_result = upload_task.get(timeout=30)
            document_id = upload_result.get('id_doc')
        except Exception as e:
            print(f"⚠️ Timeout ou erreur upload: {e}")
            document_id = None

        # Étape 4: Finalisation
        self.update_state(state='PROGRESS', meta={
            'message': 'Finalisation...',
            'progress': 95
        })

        print(f"\n{'='*80}")
        print(f"✅ TÂCHE COMPLÉTÉE AVEC SUCCÈS")
        print(f"   Relevé ID: {releve_id}")
        print(f"   Transactions insérées: {inserted_count}")
        print(f"   Document ID: {document_id}")
        print(f"{'='*80}\n")

        return {
            'success': True,
            'releve_id': releve_id,
            'transactions_count': len(parsed_data['transactions']),
            'mouvements_inserted': inserted_count,
            'document_id': document_id,
            'upload_task_id': upload_task.id,
            'bank_info': parsed_data['bank_info']
        }

    except Exception as e:
        print(f"\n❌ ERREUR DANS LA TÂCHE EXTRACTION:")
        print(f"   {str(e)}")
        import traceback
        traceback.print_exc()
        print(f"{'='*80}\n")
        # Retourne un dict d'échec au lieu d'une exception brute pour éviter la corruption du résultat Celery
        return {
            'success': False,
            'error': f"Erreur extraction relevé: {str(e)}",
            'exception_type': type(e).__name__
        }
