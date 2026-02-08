from django.views.decorators.csrf import csrf_protect
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from decimal import Decimal
import logging

from core.models.models_tables import Devis

logger = logging.getLogger(__name__)

@csrf_protect
@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_all_devis(request):
    """
    Récupère tous les devis pour une entreprise (filtrage par entreprise_id passé en query param).
    Query param attendu: ?entreprise_id=NN
    """
    entreprise_id = request.GET.get('entreprise_id')
    if not entreprise_id:
        return Response(
            {"success": False, "error": "Le paramètre entreprise_id est requis"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        entreprise_id_int = int(entreprise_id)
    except (ValueError, TypeError):
        return Response(
            {"success": False, "error": "L'entreprise_id doit être un nombre entier"},
            status=status.HTTP_400_BAD_REQUEST
        )

    try:
        # Filtrer par la colonne entreprise_id liée au ForeignKey renommé `entreprise_0`
        devis_qs = Devis.objects.filter(entreprise_0_id=entreprise_id_int).order_by('-date')
        
        print(f"📝 [get_all_devis] Devis bruts trouvés: {devis_qs.count()}")

        devis_formatted = []
        for d in devis_qs:
            # IMPORTANT: Filtrer pour n'inclure que les devis COMMERCIAUX (Ventes)
            # Exclure les devis reçus des cabinets (ceux avec cabinet_reponse)
            if d.items and isinstance(d.items, dict) and d.items.get('cabinet_reponse'):
                print(f"⏭️ [get_all_devis] Devis {d.id} ignoré (cabinet_reponse trouvé - devis cabinet)")
                continue
            
            print(f"✅ [get_all_devis] Devis {d.id} inclus (devis commercial)")
            # helper pour convertir Decimal -> float en évitant None
            def dec_to_float(x):
                if x is None:
                    return 0.0
                if isinstance(x, Decimal):
                    return float(x)
                try:
                    return float(x)
                except Exception:
                    return 0.0

            encaisse_value = dec_to_float(getattr(d, "encaisse", None))
            
            # ⭐ LOG DEBUG pour tracer l'encaisse
            # if d.id == 297:  # Votre devis de test
            #     print(f"🔍 DEBUG Devis {d.id}: encaisse DB = {d.encaisse}, encaisse formatée = {encaisse_value}")

            devis_formatted.append({
                "id": str(d.id),
                "numero": str(d.numero) if d.numero is not None else "",
                "client": str(d.client_name) if d.client_name is not None else "",
                "client_telephone": str(d.client_telephone) if getattr(d, "client_telephone", None) else "",
                "date": d.date.strftime('%Y-%m-%d') if getattr(d, "date", None) else "",
                "montantHT": dec_to_float(getattr(d, "montant_ht", None)),
                "montantTTC": dec_to_float(getattr(d, "montant_ttc", None)),
                "statut": str(d.statut) if d.statut is not None else "",
                "intitule": str(d.intitule) if d.intitule is not None else "",
                "type": str(d.type) if d.type is not None else "devis",
                "reglement": str(d.reglement) if d.reglement is not None else "",
                "remise": dec_to_float(getattr(d, "remise", None)),
                "sous_total_ht": dec_to_float(getattr(d, "sous_total_ht", None)),
                "remise_global": dec_to_float(getattr(d, "remise_global", None)),
                "encaisse": encaisse_value,  # ⭐ CRITIQUE
            })
        
        print(f"✅ [get_all_devis] Devis commerciaux filtrés: {len(devis_formatted)}/{devis_qs.count()}")

        return Response({
            "success": True,
            "devis": devis_formatted,
            "count": len(devis_formatted),
            "entreprise_id": entreprise_id_int
        }, status=status.HTTP_200_OK)

    except Exception as e:
        logger.exception("Erreur lors du chargement des devis")
        return Response({
            "success": False,
            "error": f"Erreur lors du chargement des devis: {str(e)}"
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
