from django.http import JsonResponse
from django.forms.models import model_to_dict
from core.models.models_tables import FacturationFacture, PaiementsPlanifiesBc, PaiementsEffectuesBc ,BonsCommande
import json
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication



@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_paiements_by_facture_numero(request, numero_facture):
    """
    Récupère les paiements planifiés et effectués d'une facture via son numéro
    """
    try:
        entreprise_id = request.GET.get('entreprise_id') or request.headers.get('Entreprise-ID')
        if not entreprise_id:
            return JsonResponse({'success': False, 'error': 'Entreprise-ID manquant'}, status=400)

        # Récupérer la facture
        facture = FacturationFacture.objects.filter(numero=numero_facture, entreprise_0_id=entreprise_id).first()
        if not facture:
            return JsonResponse({'success': False, 'error': 'Facture non trouvée'}, status=404)

        bc_numero = facture.bc_numero
        montant_facture = float(facture.montant_ttc or 0)

        if not bc_numero:
            return JsonResponse({
                'success': True,
                'message': "Cette facture n'est pas liée à un bon de commande",
                'paiements_planifies': [],
                'paiements_effectues': [],
                'total_planifie': 0,
                'total_effectue': 0,
                'bc_numero': None
            }, status=200)

        # Récupérer les paiements planifiés
        planifies_qs = PaiementsPlanifiesBc.objects.filter(bc_numero=bc_numero, statut='planifie').order_by('date_planifiee')
        planifies_formatted = []
        for p in planifies_qs:
            cheques_data = p.cheques or []
            if isinstance(cheques_data, str):
                try:
                    cheques_data = json.loads(cheques_data)
                except json.JSONDecodeError:
                    cheques_data = []

            meta = {}
            if cheques_data:
                first_cheque = cheques_data[0]
                meta = {
                    "numero": first_cheque.get("numero", ""),
                    "echeance": first_cheque.get("echeance", ""),
                    "note": p.notes,
                    "justificatif": p.justificatif
                }

            planifies_formatted.append({
                "id": str(p.id),
                "mode": p.mode_paiement,
                "montant": float(p.montant),
                "numeroPaiement": p.numero_paiement,
                "justificatif": p.justificatif,
                "notes": p.notes,
                "date": p.date_planifiee.strftime('%Y-%m-%d') if p.date_planifiee else "",
                "statut": p.statut,
                "cheques": cheques_data,
                "typePaiement": "planifie",
                "date_creation": p.date_creation.strftime('%Y-%m-%d %H:%M:%S') if p.date_creation else "",
                "meta": meta,
                "bcId": bc_numero
            })

        # Récupérer les paiements effectués
        effectues_qs = PaiementsEffectuesBc.objects.filter(bc_numero=bc_numero).select_related('paiement_planifie').order_by('-date_effectue')
        effectues_formatted = []
        for e in effectues_qs:
            cheques_data = e.cheques or []
            if isinstance(cheques_data, str):
                try:
                    cheques_data = json.loads(cheques_data)
                except json.JSONDecodeError:
                    cheques_data = []

            meta = {}
            if cheques_data:
                first_cheque = cheques_data[0]
                meta = {
                    "numero": first_cheque.get("numero", ""),
                    "echeance": first_cheque.get("echeance", ""),
                    "note": e.notes,
                    "justificatif": e.justificatif
                }

            effectues_formatted.append({
                "id": str(e.id),
                "mode": e.mode_paiement,
                "montant": float(e.montant),
                "numeroPaiement": e.numero_paiement,
                "justificatif": e.justificatif,
                "notes": e.notes,
                "date": e.date_effectue.strftime('%Y-%m-%d') if e.date_effectue else "",
                "statut": e.statut,
                "cheques": cheques_data,
                "typePaiement": "effectue",
                "date_creation": e.date_creation.strftime('%Y-%m-%d %H:%M:%S') if e.date_creation else "",
                "paiement_planifie_id": e.paiement_planifie.id if e.paiement_planifie else None,
                "paiement_planifie_numero": e.paiement_planifie.numero_paiement if e.paiement_planifie else None,
                "meta": meta,
                "bcId": bc_numero
            })

        total_planifie = sum(p['montant'] for p in planifies_formatted)
        total_effectue = sum(p['montant'] for p in effectues_formatted)

        return JsonResponse({
            "success": True,
            "bc_numero": bc_numero,
            "montant_facture": montant_facture,
            "paiements_planifies": planifies_formatted,
            "paiements_effectues": effectues_formatted,
            "total_planifie": total_planifie,
            "total_effectue": total_effectue,
            "solde_restant": montant_facture - total_effectue,
            "pourcentage_paye": (total_effectue / montant_facture * 100) if montant_facture > 0 else 0
        }, status=200)

    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'error': str(e)}, status=500)
