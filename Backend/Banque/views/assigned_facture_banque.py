from rest_framework.decorators import api_view, authentication_classes, permission_classes
from django.views.decorators.csrf import csrf_protect
import json
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.db import transaction
from utils.parse_amount import parse_amount
from Banque.services.assigned_paiement_to_invoice import assigned_paiement_to_invoice
from Banque.services.associer_mouvement import associer_mouvement
from Banque.services.update_lignes_ecritures import update_lignes_ecritures_compte_by_mouvement

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def assignedafacturebanque(request):
    """Route sécurisée pour sauvegarder une nouvelle facture"""

    current_user = request.user

    # Récupération de l'entreprise_id depuis les paramètres de la requête
    entreprise_id = request.GET.get('entreprise_id') or request.data.get('entreprise_id')
    if not entreprise_id:
        # 🆕 Essayer de récupérer depuis user_info dans le JSON
        try:
            data_json = request.data.get('data')
            if data_json:
                data = json.loads(data_json)
                user_info = data.get('user_info', {})
                entreprise_id = user_info.get('user', {}).get('entreprise_id')
        except:
            pass
    
    if not entreprise_id:
        return Response({'error': 'Paramètre entreprise_id manquant'}, status=400)
    try:
        entreprise_id = int(entreprise_id)
    except Exception:
        return Response({'error': 'Paramètre entreprise_id invalide'}, status=400)

    try:
        data_json = request.data.get('data')
        print(f"[DEBUG] Données reçues dans 'data': {data_json}")
        categorie_front = request.data.get('categorie')
        note = request.data.get('note')
        iid = request.data.get('id_facture')

        if not data_json:
            return Response({'error': 'Aucune donnée JSON fournie'}, status=400)

        data = json.loads(data_json)
        mouvement = data.get('mouvementData')
        user_info = data.get('user_info')

        if not user_info or 'user' not in user_info:
            return Response({'error': 'Informations utilisateur manquantes'}, status=400)

        # États des paiements
        ttc_amount = parse_amount(data.get('ttc'))
        montant_mouvement = mouvement.get("montant")
        
        # 🆕 Utiliser le statut calculé par le Frontend en priorité
        nouveauStatut = data.get('nouveauStatut')
        
        if nouveauStatut:
            # Le Frontend a calculé le statut, on l'utilise
            statu_m = nouveauStatut
            statu = "Partiellement Payée" if ttc_amount > montant_mouvement else "payée"
        else:
            # Fallback: recalculer si pas fourni par le Frontend
            statu = "Partiellement Payée" if ttc_amount > montant_mouvement else "payée"
            statu_m = "Partiellement Justifiée" if ttc_amount < montant_mouvement else "Done"

        date_operation = mouvement.get("date")
        montant = mouvement.get("montant")
        libelle = mouvement.get("libelle")
        print(f"[DEBUG] Données mouvement: date={date_operation}, montant={montant}, libelle={libelle}")
        date_paiement = date_operation  # on suppose que date de paiement = date du mouvement

        # Appel des fonctions utilitaires pour associer le paiement à la facture
        id_pf, m_id = assigned_paiement_to_invoice(current_user.email, iid, date_operation, montant, libelle, date_paiement, entreprise_id)

        res = associer_mouvement(categorie_front, note, statu, statu_m, current_user.id, id_pf, iid, m_id, entreprise_id, montant_justifie=montant_mouvement, montant_facture=ttc_amount)

        # Mise à jour de la deuxième ligne d'écriture liée au mouvement
        # On récupère le type de la facture (achat/vente) depuis les données reçues
        type_value = categorie_front
        update_ok = update_lignes_ecritures_compte_by_mouvement(m_id, type_value)
        print(f"[DEBUG] Résultat update_lignes_ecritures_compte_by_mouvement: {update_ok}")

        return Response({
            "message": "Données reçues",
            "res": res,
            "user": current_user.email,
            "update_lignes_ecritures": update_ok
        }, status=200)

    except Exception as e:
        print(f"❌ Erreur dans la route /assignedafacturebanque : {e}")
        return Response({'error': 'Erreur interne du serveur'}, status=500)