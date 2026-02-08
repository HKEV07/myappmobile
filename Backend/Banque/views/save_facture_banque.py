from Banque.services.update_lignes_ecritures import update_lignes_ecritures_compte_by_mouvement
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
import json
from utils.azure_storage import storage_file
from utils.parse_amount import parse_amount
from Achats.services.categorie import get_categorie_id_by_libelle
from Ventes.services.insert_vente import ventes_insert
from Achats.services.insert_achat import achats_insert
from Banque.services.insert_paiement_facture import insert_paiement_facture
from Banque.services.associer_mouvement import associer_mouvement

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def saveafacturebanque(request):
    try:
        current_user = request.user

        d = request.data.get("data")
        categorie_front = request.data.get("categorie")
        note = request.data.get("note")

        if not d:
            return Response({"error": "Aucune donnée JSON fournie"}, status=400)

        da = json.loads(d)
        user_info = da.get("user_info")

        try:
            current_user_id = user_info["user"]["id"]
            current_user_a = user_info["user"]["denomination"]
            entreprise_id = user_info["user"]["entreprise_id"]
        except (KeyError, TypeError) as e:
            # 🆕 Fallback: Essayer de récupérer entreprise_id du query parameter
            entreprise_id = request.GET.get("entreprise_id")
            if not entreprise_id:
                return Response({"error": f"Paramètre entreprise_id manquant. Erreur user_info: {e}"}, status=400)
            # Essayer de récupérer les autres paramètres du user courant si disponible
            try:
                current_user_id = user_info["user"]["id"]
                current_user_a = user_info["user"]["denomination"]
            except (KeyError, TypeError):
                current_user_id = current_user.id
                current_user_a = current_user.username

        # ----------- PDF -------------
        pdf_file = request.FILES.get("pdf")
        if not pdf_file:
            return Response({"error": "Aucun fichier PDF fourni"}, status=400)

        filename = request.data.get("FileName") or pdf_file.name

        # Upload Azure
        operation = "Facture_validation"
        id_doc = storage_file(filename, pdf_file, operation, current_user_a, current_user_id)

        # ----------- Status paiement -----------
        mouvement = da.get("mouvementData", {})
        ttc = parse_amount(da.get("ttc"))
        montant_mvt = mouvement.get("montant", 0)

        # 🆕 Récupérer le statut envoyé par le Frontend
        statu_m = da.get("statu_m") or da.get("nouveauStatut")
        
        # Si pas de statut envoyé, calculer localement
        if not statu_m:
            if ttc >= montant_mvt:
                statu_m = "justifiée"
            else:
                statu_m = "Partiellement Justifiée"
        print(f"TTTTTTTTTTTTTTTTTTT montant_ttc: {ttc}, montant_mvt: {montant_mvt}, statu_m: {statu_m}")
        # Statut de la facture (elle est toujours "payée" si on la crée)
        statu = "payée"

        # ----------- Validation champs -----------
        # Type est obligatoire et doit être valide
        type_value = (da.get('type') or '').lower().strip()
        print("🔍 Type de facture reçu :", type_value)
        if not type_value or type_value not in ['achat', 'vente']:
            return Response({"error": "Type doit être 'achat' ou 'vente'"}, status=400)
        
        # Devise doit être fournie
        if not da.get('devise'):
            return Response({"error": "Devise est requise"}, status=400)
        
        # dateFacture et categorieDepense - try to extract from other fields if missing
        date_facture = da.get('dateFacture', '').strip()
        categorie_depense = da.get('categorieDepense', '').strip()
        
        # Si dateFacture est vide, on peut utiliser la date du mouvement
        if not date_facture and da.get('mouvementData', {}).get('date'):
            date_facture = da.get('mouvementData', {}).get('date')
        
        if not date_facture:
            return Response({"error": "Une date de facture est requise"}, status=400)
        
        if not categorie_depense:
            return Response({"error": "Une catégorie de dépense est requise"}, status=400)

        # Journal
        type_value = (da.get('type') or '').lower()
        id_journal = 1 if type_value == "achat" else 2 if type_value == "vente" else None

        # Catégorie
        categorie_id = get_categorie_id_by_libelle(
            da.get("categorieDepense"),
            entreprise_id
        )

        facture_data = {
            'date': da.get('date', ''),
            'taille': da.get('taille', ''),
            'date_facture': da.get('dateFacture'),
            'fournisseur': da.get('fournisseur'),
            'client': da.get('client'),
            'numero_facture': da.get('numrofacture'),
            'categorie_depense': da.get('categorieDepense'),
            'type': da.get('type'),
            'devise': da.get('devise'),
            'ht': parse_amount(da.get('ht')),
            'tva': parse_amount(da.get('tva')),
            'ttc': ttc,
            'categorie_id': categorie_id,
            'id_journal': id_journal,
            'id_doc': id_doc
        }

        # ----------- Insertion en base -----------
        if da.get('type') == "achat":
            achats_insert(facture_data, entreprise_id)

        elif da.get('type') == "vente":
            ventes_insert(facture_data, entreprise_id)

        # ----------- Paiement + mouvement -----------
        numero_facture = facture_data['numero_facture']
        date_op = mouvement.get("date")
        montant = mouvement.get("montant")
        libelle = mouvement.get("libelle")

        id_pf, facture_id, m_id = insert_paiement_facture(
            entreprise_id,
            numero_facture,
            date_op,
            montant,
            libelle,
            date_op,
            type_facture=da.get('type')
        )

        # Associer mouvement
        res = associer_mouvement(
            categorie_front,
            note,
            statu,
            statu_m,
            current_user.id,
            id_pf,
            facture_id,
            m_id,
            entreprise_id,
            montant_justifie=montant_mvt,
            montant_facture=ttc
        )
        update_ok = update_lignes_ecritures_compte_by_mouvement(m_id,type_value)
        print(f"[DEBUG] Résultat update_lignes_ecritures_compte_by_mouvement: {update_ok}")

        return Response({
            "message": "Données reçues",
            "facture": facture_data,
            "res": res,
            "user": current_user.email
        })

    except Exception as e:
        print("❌ Erreur De save_Facture_Banque :", e)
        return Response({"error": str(e)}, status=500)
