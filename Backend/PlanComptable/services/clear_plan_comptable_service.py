import logging
from django.db import connection, transaction

def clear_plan_comptable_service():
    """
    Supprime tous les comptes de la table plan_comptable.
    Retourne le nombre de comptes supprimés.
    """
    try:
        with transaction.atomic():
            with connection.cursor() as cursor:
                # Compter avant suppression
                cursor.execute("SELECT COUNT(*) FROM plan_comptable")
                count_before = cursor.fetchone()[0]

                # Supprimer tout
                cursor.execute("DELETE FROM plan_comptable")

        logging.info(f"{count_before} comptes supprimés de la table plan_comptable")
        return count_before

    except Exception as e:
        logging.error(f"Erreur lors du vidage du plan comptable : {str(e)}")
        raise e
