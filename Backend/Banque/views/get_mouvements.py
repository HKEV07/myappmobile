from rest_framework.decorators import api_view, authentication_classes, permission_classes
from django.views.decorators.csrf import csrf_protect
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from Banque.services.get_mouvements_bancaires import get_mouvements_bancaires
from Banque.services.get_sold_init import get_last_solde_initial
from Banque.security import (
    require_mouvements_access,
    validate_date_range,
    audit_log_access,
    sanitize_error_message
)
from datetime import datetime
import json
import logging

logger = logging.getLogger('mouvements_security')

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
@require_mouvements_access  # ✅ SECURITY: Permission check + rate limiting
def afficher_mouvements(request):
    """
    🔐 SECURE endpoint to retrieve bank movements (mouvements bancaires)
    
    Security Features:
    1. Permission check (via decorator)
    2. Rate limiting (via decorator)
    3. Audit logging
    4. Input validation
    5. Error sanitization
    """
    try:
        current_user = request.user
        
        # ✅ Use validated entreprise_id from decorator
        entreprise_id = request.validated_entreprise_id
        
        # ✅ Validate optional date parameters strictly
        date_debut = request.query_params.get('date_debut')
        date_fin = request.query_params.get('date_fin')
        
        date_valid, date_range, date_error = validate_date_range(date_debut, date_fin)
        if not date_valid:
            logger.warning(f"🔴 Date validation failed: {date_error} (user: {current_user.id})")
            return Response(
                {'success': False, 'message': date_error},
                status=400
            )

        # ✅ Get movements (with double filter applied in service)
        sold_init = get_last_solde_initial(entreprise_id)
        mouvements_data = json.loads(get_mouvements_bancaires(entreprise_id))
        
        # ✅ Apply date filtering if provided
        if date_range and isinstance(mouvements_data, list):
            date_debut_obj, date_fin_obj = date_range
            try:
                mouvements_data = [
                    m for m in mouvements_data
                    if m.get('Date') and date_debut_obj <= datetime.strptime(m.get('Date', ''), '%Y-%m-%d').date() <= date_fin_obj
                ]
                logger.info(f"✅ Filtered {len(mouvements_data)} movements for date range {date_debut_obj} to {date_fin_obj}")
            except Exception as e:
                logger.error(f"❌ Date filtering error: {str(e)}")
                return Response(
                    {'success': False, 'message': 'Erreur lors du filtrage par date'},
                    status=400
                )

        # ✅ Log export if many records requested
        if len(mouvements_data) > 50:
            from Banque.security import audit_log_export
            audit_log_export(
                user_id=current_user.id,
                entreprise_id=entreprise_id,
                record_count=len(mouvements_data),
                format_type="json_api"
            )

        logger.info(f"✅ Successfully returned {len(mouvements_data)} movements for user {current_user.id}, entreprise {entreprise_id}")
        
        return Response({
            'success': True,
            'data': mouvements_data,
            'sold_init': sold_init,
            'count': len(mouvements_data)
        }, status=200)

    except ValueError as ve:
        error_msg = sanitize_error_message(str(ve))
        logger.error(f"❌ ValueError in afficher_mouvements: {str(ve)}")
        return Response(
            {'success': False, 'message': error_msg},
            status=400
        )
    except Exception as e:
        error_msg = sanitize_error_message(str(e))
        logger.error(f"❌ Unexpected error in afficher_mouvements: {str(e)}")
        return Response(
            {'success': False, 'message': 'Erreur serveur lors de la récupération des mouvements'},
            status=500
        )

