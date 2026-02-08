import re
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect

from Relives_bancaires.services import releves_insert
from utils.response_utils import success_response, error_response

@api_view(['POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def enregistrer_releve(request):
    """
    API endpoint to register a bank statement (relevé bancaire).
    """

    try:
        # 1️⃣ Récupération des données JSON
        data = request.data
        print(f"✅ Données reçues : {data}")

        if not data:
            return error_response("Aucune donnée reçue", 400)

        # 2️⃣ Validation des champs requis
        required_fields = [
            'date', 'taille', 'banque', 'DateOperation', 'Sens',
            'StatutRapprochement', 'SourceImport', 'Montant', 'Libelle'
        ]
        missing_fields = [
            field for field in required_fields
            if not data.get(field) or str(data.get(field)).strip() == ''
        ]

        if missing_fields:
            return error_response(
                f"Les champs suivants sont requis : {', '.join(missing_fields)}",
                400
            )
        try:
            entreprise_id = request.user.entreprise_id
            if not entreprise_id:
                return error_response("Utilisateur non associé à une entreprise", 403)
            print(f"🏢 Entreprise ID: {entreprise_id}")
        except AttributeError:
            return error_response("Impossible de récupérer l'entreprise de l'utilisateur", 500)

        # 3️⃣ Fonction utilitaire pour nettoyer les montants
        def parse_amount(value):
            try:
                if not value:
                    return 0.0
                cleaned = re.sub(r'[^\d,.-]', '', str(value))
                cleaned = cleaned.replace(',', '.')
                return float(cleaned)
            except (ValueError, TypeError):
                return 0.0

        # 4️⃣ Préparation des données pour insertion
        releve_data = {
            'date': data.get('date', ''),
            'taille': data.get('taille', ''),
            'banque': data.get('banque', ''),
            'iban': data.get('iban', ''),  # ✅ AJOUT
            'soldinit': data.get('soldInit', ''),
            'soldend': data.get('soldEnd', ''),
            'date_operation': data.get('DateOperation', ''),
            'sens': data.get('Sens', ''),
            'statut_rapprochement': data.get('StatutRapprochement', ''),
            'source_import': data.get('SourceImport', ''),
            'montant': parse_amount(data.get('Montant')),
            'libelle': data.get('Libelle', '')
        }

        print(f"📦 Données préparées pour insertion : {releve_data}")
        
        releve_id = data.get('releve_id')  # Peut être None
        print(f"🔑 Releve ID (si fourni): {releve_id}")

        # 5️⃣ Insertion dans la base de données
        res = releves_insert(releve_data, entreprise_id, releve_id)
        print(f"✅ Résultat de l'insertion : {res}")

        return success_response({
            "message": "Relevé bancaire enregistré avec succès",
            "releve": releve_data,
            "res": res,
            "user": request.user.email,  # ✅ DRF user info
        }, 200)

    except Exception as e:
        print(f"❌ Erreur dans la route /enregistrer_releve : {e}")
        return error_response("Erreur interne du serveur", 500)
