from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
import json
from core.models.models_tables import EcrituresComptables, LignesEcritures
from Entreprises.models import Entreprises
from Revision.Journaux.models import JournauxComptables

@require_http_methods(["POST"])
@csrf_exempt
def update_ecriture_view(request):
    """
    Endpoint pour mettre à jour les écritures d'une écriture comptable
    POST data:
    {
        "entreprise_id": 1,
        "journal_id": 1,
        "numero_ecriture": 1,
        "ecritures": [
            {
                "id": 1,
                "compte_comptable": 512000,
                "libelle": "Encaissement client",
                "debit": 1500.00,
                "credit": 0.00,
                "lettrage": ""
            },
            ...
        ]
    }
    """
    try:
        print("🔧 UPDATE_ECRITURE_VIEW: Début du traitement")
        data = json.loads(request.body)
        print(f"📥 Données reçues: {json.dumps(data, indent=2)}")
        
        entreprise_id = data.get("entreprise_id")
        ecritures_data = data.get("ecritures", [])
        
        print(f"   - entreprise_id: {entreprise_id}")
        print(f"   - nombre écritures: {len(ecritures_data)}")
        
        if not entreprise_id or not ecritures_data:
            print(f"❌ Données manquantes: entreprise_id={entreprise_id}, ecritures={len(ecritures_data)}")
            return JsonResponse({"error": "Données manquantes"}, status=400)
        
        # Vérifier que l'entreprise existe
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
            print(f"✅ Entreprise trouvée: {entreprise.nom}")
        except Entreprises.DoesNotExist:
            print(f"❌ Entreprise {entreprise_id} introuvable")
            return JsonResponse({"error": f"Entreprise {entreprise_id} introuvable"}, status=404)
        
        # Mettre à jour chaque écriture
        updated_ids = []
        for idx, ecriture_data in enumerate(ecritures_data):
            ecriture_id = ecriture_data.get("id")
            print(f"\n   Traitement écriture[{idx}]: id={ecriture_id}")
            
            try:
                ecriture = LignesEcritures.objects.get(id=ecriture_id)
                print(f"      ✅ Ligne trouvée")
                
                # Mettre à jour les champs
                compte_ancien = ecriture.compte_comptable
                libelle_ancien = ecriture.libelle_ligne
                
                ecriture.compte_comptable = ecriture_data.get("compte_comptable", ecriture.compte_comptable)
                ecriture.libelle_ligne = ecriture_data.get("libelle", ecriture.libelle_ligne)
                ecriture.debit = ecriture_data.get("debit", 0)
                ecriture.credit = ecriture_data.get("credit", 0)
                
                print(f"      Compte: {compte_ancien} → {ecriture.compte_comptable}")
                print(f"      Libellé: {libelle_ancien} → {ecriture.libelle_ligne}")
                
                ecriture.save()
                updated_ids.append(ecriture_id)
                print(f"      ✅ Sauvegardée")
                
            except LignesEcritures.DoesNotExist:
                print(f"      ❌ Écriture {ecriture_id} introuvable")
                return JsonResponse(
                    {"error": f"Écriture {ecriture_id} introuvable"},
                    status=404
                )
        
        print(f"\n✅ UPDATE COMPLETE: {len(updated_ids)} écriture(s) mise(s) à jour")
        return JsonResponse({
            "success": True,
            "message": f"{len(updated_ids)} écriture(s) mise(s) à jour",
            "updated_ids": updated_ids
        })
        
    except json.JSONDecodeError as e:
        print(f"❌ JSON invalide: {str(e)}")
        return JsonResponse({"error": "Données JSON invalides"}, status=400)
    except Exception as e:
        print(f"❌ Erreur update_ecriture: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({"error": str(e)}, status=500)
