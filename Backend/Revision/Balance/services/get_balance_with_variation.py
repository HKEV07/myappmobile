from .get_balance_comptable import get_balance_comptable
import pandas as pd

def get_balance_with_variation(id_en, date_debut, date_fin):
    """
    Calcule la balance pour la période N et N-1 et retourne la variation.
    """
    try:
        # Période N
        df_n = get_balance_comptable(id_en, date_debut, date_fin)
        
        if not df_n:
            return pd.DataFrame()

        df_n = pd.DataFrame(df_n)
        
        # Ajouter les colonnes de variation vides pour maintenant
        df_n["Solde N-1"] = 0.0
        df_n["Variation"] = 0.0
        df_n["Variation %"] = None

        return df_n
    
    except Exception as e:
        print(f"❌ Erreur dans get_balance_with_variation: {e}")
        raise