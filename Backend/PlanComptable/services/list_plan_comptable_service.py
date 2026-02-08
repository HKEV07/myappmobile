# Comptabilite/services/list_plan_comptable_service.py
from core.models.models_tables import PlanComptable
import logging

def list_plan_comptable_service(entreprise_id):
    try:
        comptes_queryset = PlanComptable.objects.filter(
            entreprise_id=entreprise_id
        ).order_by('compte_principal')

        comptes = [compte.to_dict() for compte in comptes_queryset]
        return comptes

    except Exception as e:
        logging.error(f"Erreur lors de la récupération du plan comptable: {str(e)}")
        raise e
