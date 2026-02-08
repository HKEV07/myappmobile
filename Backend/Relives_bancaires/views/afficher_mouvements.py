"""
Endpoint pour afficher tous les mouvements bancaires de l'entreprise.
Remplace l'ancien module BANQUE.afficher_mouvements qui a été supprimé.
"""
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from django.db.models import Q
from datetime import datetime, timedelta
from core.models.models_tables import MouvementsBancaires, Releve, Entreprises


@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def afficher_mouvements(request):
    """
    ⭐ Récupère tous les mouvements bancaires de l'entreprise.
    
    Query params (optionnels):
        entreprise_id: ID de l'entreprise (obligatoire)
        date_debut: Date de début au format YYYY-MM-DD
        date_fin: Date de fin au format YYYY-MM-DD
        banque: Filtrer par banque/journal
        sens: Filtrer par CREDIT ou DEBIT
        limite: Nombre de mouvements à retourner (défaut: 100)
        offset: Offset pour la pagination (défaut: 0)
    
    Response:
    {
        "success": true,
        "count": 250,
        "mouvements": [
            {
                "id": 1,
                "date_operation": "2025-01-30",
                "montant": 1500.00,
                "libelle": "VIREMENT",
                "sens": "CREDIT",
                "banque": "Crédit Agricole",
                "releve_id": 10,
                "reference": "REF123",
                "date_valeur": "2025-01-30",
                "piece_comptable": "AC/2025/0001",
                "code_categorie": "100",
                "raison_mouvement": "Facture client"
            }
        ]
    }
    """
    try:
        # Récupérer l'ID de l'entreprise
        entreprise_id = request.GET.get('entreprise_id')
        if not entreprise_id:
            return Response(
                {"success": False, "error": "entreprise_id est requis"},
                status=400
            )
        
        # Vérifier que l'entreprise existe
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response(
                {"success": False, "error": "Entreprise non trouvée"},
                status=404
            )
        
        # Construire la requête de base
        # Relation: MouvementsBancaires -> Releve -> ComptesBancaires -> Entreprises
        query = MouvementsBancaires.objects.filter(
            releve__compte_bancaire__entreprise_id=entreprise_id
        ).select_related('releve', 'releve__compte_bancaire').order_by('-date_operation')
        
        # Filtre par date de début
        date_debut = request.GET.get('date_debut')
        if date_debut:
            try:
                debut = datetime.strptime(date_debut, '%Y-%m-%d').date()
                query = query.filter(date_operation__gte=debut)
            except ValueError:
                return Response(
                    {"success": False, "error": "Format date_debut invalide (YYYY-MM-DD)"},
                    status=400
                )
        
        # Filtre par date de fin
        date_fin = request.GET.get('date_fin')
        if date_fin:
            try:
                fin = datetime.strptime(date_fin, '%Y-%m-%d').date()
                query = query.filter(date_operation__lte=fin)
            except ValueError:
                return Response(
                    {"success": False, "error": "Format date_fin invalide (YYYY-MM-DD)"},
                    status=400
                )
        
        # Filtre par banque/journal
        banque = request.GET.get('banque')
        if banque:
            query = query.filter(releve__banque__icontains=banque)
        
        # Filtre par sens (CREDIT ou DEBIT)
        sens = request.GET.get('sens')
        if sens and sens.upper() in ['CREDIT', 'DEBIT']:
            query = query.filter(sens=sens.upper())
        
        # Pagination
        try:
            limite = int(request.GET.get('limite', 100))
            offset = int(request.GET.get('offset', 0))
            
            # Limiter la limite max à 500
            if limite > 500:
                limite = 500
        except ValueError:
            limite = 100
            offset = 0
        
        # Compter le total
        total_count = query.count()
        
        # Appliquer la pagination
        mouvements_paginates = query[offset:offset + limite]
        
        # Sérialiser les mouvements
        mouvements_data = []
        for mouvement in mouvements_paginates:
            # Obtenir le nom de la banque via compte_bancaire
            nom_banque = ""
            if mouvement.releve and mouvement.releve.compte_bancaire:
                nom_banque = mouvement.releve.compte_bancaire.nom_banque or ""
            
            mouvements_data.append({
                "id": mouvement.id,
                "date_operation": mouvement.date_operation.isoformat() if mouvement.date_operation else None,
                "montant": float(mouvement.montant) if mouvement.montant else 0.0,
                "libelle": mouvement.libelle or "",
                "sens": mouvement.sens or "",
                "banque": nom_banque,
                "releve_id": mouvement.releve_id,
                "reference": mouvement.reference or "",
                "date_valeur": mouvement.date_valeur.isoformat() if mouvement.date_valeur else None,
                "piece_comptable": mouvement.piece_comptable or "",
                "code_categorie": mouvement.code_categorie or "",
                "raison_mouvement": mouvement.raison_mouvement or "",
            })
        
        return Response({
            "success": True,
            "count": total_count,
            "offset": offset,
            "limite": limite,
            "mouvements": mouvements_data
        })
    
    except Exception as e:
        print(f"❌ Erreur afficher_mouvements: {e}")
        import traceback
        traceback.print_exc()
        return Response(
            {"success": False, "error": str(e)},
            status=500
        )
