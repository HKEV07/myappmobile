from datetime import datetime
from core.models.models_tables import LignesEcritures
import pandas as pd
from .get_balance_with_variation import get_balance_with_variation

def balance_comptable_service(entreprise_id, date_debut_str, date_fin_str):
    """
    Retourne la balance comptable avec variation pour une entreprise
    """

    if not date_debut_str or not date_fin_str:
        return None, "date_debut et date_fin sont requis"

    try:
        date_debut = datetime.strptime(date_debut_str, "%Y-%m-%d").date()
        date_fin = datetime.strptime(date_fin_str, "%Y-%m-%d").date()
    except ValueError:
        return None, "Format de date invalide. Utiliser YYYY-MM-DD."

    # Appel à la fonction existante (qui retourne un DataFrame)
    df = get_balance_with_variation(entreprise_id, date_debut, date_fin)

    if df is None or df.empty:
        return None, "Aucune donnée de balance trouvée pour cette période."

    return df, None
