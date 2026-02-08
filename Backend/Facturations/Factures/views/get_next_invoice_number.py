from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from django.http import JsonResponse
from core.models.models_tables import FacturationFacture
from django.db.models import Q, Max
import json
import re
from datetime import datetime


@api_view(["GET"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_next_invoice_number(request):
    """
    Récupère le prochain numéro de facture disponible pour une entreprise
    
    Paramètres:
    - entreprise_id: ID de l'entreprise (requis)
    - format: Format du numéro (ex: "FT-{YYYY}{MM}-{NNN}") (optionnel, défaut: "FT-{YYYY}{MM}-{NNN}")
    
    Retour:
    {
        "success": true,
        "next_number": "FT-202512-002",
        "next_sequence": 2,
        "format": "FT-{YYYY}{MM}-{NNN}"
    }
    """
    try:
        entreprise_id = request.GET.get("entreprise_id")
        if not entreprise_id:
            return JsonResponse({
                "success": False,
                "error": "entreprise_id est requis"
            }, status=400)
        
        format_pattern = request.GET.get("format", "FT-{YYYY}{MM}-{NNN}")
        
        # Déterminer le pattern de regex basé sur le format
        # Format: "FT-{YYYY}{MM}-{NNN}" → Regex: "FT-(\d{4})(\d{2})-(\d+)"
        regex_pattern = format_pattern
        regex_pattern = regex_pattern.replace("{YYYY}", r"(\d{4})")
        regex_pattern = regex_pattern.replace("{MM}", r"(\d{2})")
        regex_pattern = regex_pattern.replace("{NNN}", r"(\d+)")
        
        now = datetime.now()
        current_year = str(now.year)
        current_month = str(now.month).zfill(2)
        
        # Récupérer tous les numéros de facture pour cette entreprise et ce mois/année
        factures = FacturationFacture.objects.filter(
            entreprise_0_id=entreprise_id
        ).values_list('numero', flat=True)
        
        max_sequence = 0
        
        for numero in factures:
            try:
                # Vérifier si le numéro correspond au pattern
                match = re.search(regex_pattern, str(numero))
                if match:
                    groups = match.groups()
                    
                    # Vérifier si c'est le mois/année actuel
                    if len(groups) >= 3:
                        # Cas avec {YYYY}{MM}
                        year = groups[0]
                        month = groups[1]
                        sequence = int(groups[2])
                        
                        if year == current_year and month == current_month:
                            max_sequence = max(max_sequence, sequence)
                    elif len(groups) >= 1:
                        # Cas sans {YYYY}{MM} (juste {NNN})
                        sequence = int(groups[0])
                        max_sequence = max(max_sequence, sequence)
            except (ValueError, IndexError):
                # Ignorer les numéros qui ne correspondent pas au pattern
                continue
        
        next_sequence = max_sequence + 1
        
        # Générer le prochain numéro
        next_number = format_pattern
        next_number = next_number.replace("{YYYY}", current_year)
        next_number = next_number.replace("{MM}", current_month)
        next_number = next_number.replace("{NNN}", str(next_sequence).zfill(3))
        
        return JsonResponse({
            "success": True,
            "next_number": next_number,
            "next_sequence": next_sequence,
            "format": format_pattern,
            "current_year": current_year,
            "current_month": current_month
        }, status=200)
        
    except Exception as e:
        print(f"❌ Erreur get_next_invoice_number: {e}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            "success": False,
            "error": str(e)
        }, status=500)
