def determiner_statut_cheque(paiement_type, mode_paiement):
    """Détermine le statut initial d'un chèque ou traite"""
    mode_lower = mode_paiement.lower()
    
    if paiement_type == 'planifie':
        if mode_lower in ['chèque', 'cheque']:
            return '🟡 Reçu'
        else:  # traite
            return '📦 En portefeuille'
    else:  # effectue
        return '🟢 Encaissé'