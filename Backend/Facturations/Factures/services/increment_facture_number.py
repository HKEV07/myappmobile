from datetime import datetime
import re

def increment_facture_number(last_number: str) -> str:
    """
    Incrémente un numéro de facture en conservant le même format
    """
    if not last_number:
        now = datetime.now()
        return f"FT-{now.year}{now.month:02d}-001"
    
    # Trouver tous les groupes de chiffres dans le numéro
    parts = re.split(r'(\d+)', last_number)
    
    # Parcourir de la fin vers le début pour trouver le dernier groupe numérique
    for i in range(len(parts) - 1, -1, -1):
        if parts[i].isdigit():
            # Incrémenter ce groupe en conservant le padding (zéros à gauche)
            original_length = len(parts[i])
            incremented = int(parts[i]) + 1
            parts[i] = str(incremented).zfill(original_length)
            break
    
    return ''.join(parts)