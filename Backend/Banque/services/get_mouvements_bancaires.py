import json
import logging
from django.db.models import Q, Case, When, Value, CharField, F
from core.models.models_tables import MouvementsBancaires

logger = logging.getLogger('mouvements_security')

def get_mouvements_bancaires(entreprise_id: int):
    """
    🔐 SECURE function to retrieve bank movements
    
    Security:
    1. Double filter: compte_bancaire__entreprise_id AND entreprise_id
    2. Prevents data leakage between companies
    3. Logging for audit trail
    
    Args:
        entreprise_id: Enterprise ID (already validated by caller)
    
    Returns:
        JSON string with movements
    """

    try:
        # Validate input (defensive programming)
        try:
            entreprise_id = int(entreprise_id)
            if entreprise_id <= 0:
                raise ValueError(f"Invalid entreprise_id: {entreprise_id}")
        except (ValueError, TypeError) as e:
            logger.error(f"❌ Invalid entreprise_id: {str(e)}")
            return json.dumps({"error": "Invalid entreprise_id"}, ensure_ascii=False)

        logger.info(f"✅ Retrieving movements for entreprise_id: {entreprise_id}")

        # 1️⃣ Double filter to prevent data leakage
        # CRITICAL: Filter by BOTH compte_bancaire__entreprise_id AND mouvement.entreprise_id
        mouvements = (
            MouvementsBancaires.objects
            .filter(
                compte_bancaire__entreprise_id=entreprise_id,  # From bank account
                entreprise_id=entreprise_id  # ✅ CRITICAL: Direct filter on mouvement.entreprise_id
            )
            .distinct()
            .order_by('-date_operation')
        )

        logger.info(f"✅ Query executed. Found {mouvements.count()} movements")

        # 2️⃣ Add display status annotation (no security impact)
        mouvements = mouvements.annotate(
            statut_validation_display=Case(
                When(
                    Q(
                        paiementsfactures__mouvement_bancaire_id__isnull=False,
                        paiementsfactures__facture_id__isnull=False
                    )
                    & ~Q(statut_rapprochement__in=['Done', 'Partiellement Justifiée']),
                    then=Value('Associe')
                ),
                default=F('statut_rapprochement'),
                output_field=CharField()
            )
        )

        # 3️⃣ Transform to list of dictionaries
        result = []
        for m in mouvements:
            # 🆕 Use statut_validation if set, otherwise use the display logic
            statut = m.statut_validation if m.statut_validation else getattr(m, "statut_validation_display", m.statut_rapprochement)
            
            movement_dict = {
                "mouvement_id": m.id,
                "Date": m.date_operation.strftime("%Y-%m-%d") if m.date_operation else None,
                "Libellé": m.libelle,
                "Montant": float(m.montant) if m.montant is not None else None,
                "Sens": m.sens,
                "Categorie": m.categorie,
                "Statut_validation": statut
            }
            result.append(movement_dict)

        logger.info(f"✅ Successfully formatted {len(result)} movements for JSON response")

        # 4️⃣ Return as JSON
        return json.dumps(result, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"❌ Error in get_mouvements_bancaires: {str(e)}", exc_info=True)
        return json.dumps({"error": "Error retrieving movements"}, ensure_ascii=False)

