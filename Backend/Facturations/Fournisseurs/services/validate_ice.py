def validate_ice(ice):
    """Valider le format ICE (15 chiffres pour le Maroc)"""
    if not ice:
        return True  # ICE optionnel
    return len(ice) == 15 and ice.isdigit()