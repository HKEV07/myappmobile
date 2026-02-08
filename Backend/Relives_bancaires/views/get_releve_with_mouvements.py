"""
Endpoint pour récupérer un relevé bancaire spécifique avec ses mouvements
"""
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from core.models.models_tables import Releve, MouvementsBancaires


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_releve_with_mouvements(request):
    """
    ⭐ Récupère un relevé bancaire avec tous ses mouvements.
    
    Query params:
        releve_id: ID du relevé à récupérer
        entreprise_id: ID de l'entreprise (pour validation)
    
    Response:
    {
        "success": true,
        "releve": {
            "id": 364,
            "intitule": "Relevé...",
            "banque": "...",
            "date_debut": "2025-01-30",
            "date_fin": "2025-04-30",
            "solde_debut": 284361.2,
            "solde_fin": 270736.91,
            "nombre_transactions": 87,
            "fichier": "..."
        },
        "mouvements": [
            {
                "id": 1,
                "date_operation": "2025-01-30",
                "montant": "100.00",
                "libelle": "VIREMENT...",
                "sens": "CREDIT",
                ...
            }
        ]
    }
    """
    try:
        releve_id = request.query_params.get('releve_id')
        entreprise_id = request.query_params.get('entreprise_id')
        
        if not releve_id:
            return Response({"error": "releve_id required"}, status=400)
        
        # Récupérer le relevé
        try:
            releve = Releve.objects.get(id=releve_id)
        except Releve.DoesNotExist:
            return Response({"error": "Relevé non trouvé"}, status=404)
        
        # Vérifier les permissions (entreprise_id optionnel)
        if entreprise_id:
            try:
                if releve.compte_bancaire.entreprise_id != int(entreprise_id):
                    return Response({"error": "Accès non autorisé"}, status=403)
            except:
                pass
        
        # Formater le relevé
        releve_data = {
            "id": releve.id,
            "intitule": str(releve),
            "banque": releve.compte_bancaire.nom_banque if releve.compte_bancaire else None,
            "iban": releve.compte_bancaire.iban if releve.compte_bancaire else None,
            "date_debut": releve.date_debut.isoformat() if releve.date_debut else None,
            "date_fin": releve.date_fin.isoformat() if releve.date_fin else None,
            "solde_debut": float(releve.solde_init) if releve.solde_init else 0,
            "solde_fin": float(releve.solde_fin) if releve.solde_fin else 0,
            "fichier": releve.fichier,
            "document_id": releve.document_id,
            "created_at": releve.created_at.isoformat() if releve.created_at else None
        }
        
        # Récupérer les mouvements
        mouvements = MouvementsBancaires.objects.filter(releve_id=releve_id).order_by('date_operation')
        
        mouvements_data = []
        for m in mouvements:
            mouvements_data.append({
                "id": m.id,
                "date_operation": m.date_operation.isoformat() if m.date_operation else None,
                "montant": float(m.montant) if m.montant else 0,
                "montant_str": f"{float(m.montant):.2f}" if m.montant else "0.00",
                "libelle": m.libelle,
                "sens": m.sens,  # CREDIT ou DEBIT
                "banque": m.banque,
                "iban": m.iban,
                "source_import": m.source_import
            })
        
        releve_data["nombre_transactions"] = len(mouvements_data)
        
        return Response({
            "success": True,
            "releve": releve_data,
            "mouvements": mouvements_data
        }, status=200)
    
    except Exception as e:
        print(f"❌ Erreur get_releve_with_mouvements: {e}")
        import traceback
        traceback.print_exc()
        return Response({"error": str(e)}, status=500)
