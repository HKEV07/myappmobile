"""
Service pour trouver le prochain numéro de journal disponible
"""
from core.models.models_tables import JournauxComptables
import logging

logger = logging.getLogger(__name__)


def find_next_journal_numero(prefix="BAN", entreprise_id=None):
    """
    Trouve le prochain numéro de journal disponible avec le préfixe donné.
    
    Args:
        prefix: Préfixe du journal (ex: "BAN" pour BAN 01, BAN 02...)
        entreprise_id: ID de l'entreprise (pour filtrer par entreprise si nécessaire)
    
    Returns:
        str: Le prochain code journal (ex: "BAN01", "BAN02")
    """
    try:
        # Chercher tous les journaux avec ce préfixe
        query = JournauxComptables.objects.filter(code__startswith=prefix)
        
        if entreprise_id:
            query = query.filter(entreprise_id=entreprise_id)
        
        # Récupérer les codes existants
        existing_codes = list(query.values_list('code', flat=True))
        
        if not existing_codes:
            # Premier journal
            next_numero = f"{prefix}01"
            logger.info(f"✅ Prochain journal: {next_numero} (premier)")
            return next_numero
        
        # Extraire les numéros (ex: "BAN01" → 1, "BAN02" → 2)
        numbers = []
        for code in existing_codes:
            try:
                # Enlever le préfixe et convertir en nombre
                num_str = code.replace(prefix, '')
                numbers.append(int(num_str))
            except ValueError:
                continue
        
        if numbers:
            next_num = max(numbers) + 1
        else:
            next_num = 1
        
        # Formater avec zéro padding (ex: 01, 02, ... 10, 11...)
        next_codigo = f"{prefix}{str(next_num).zfill(2)}"
        logger.info(f"✅ Prochain journal: {next_codigo}")
        return next_codigo
        
    except Exception as e:
        logger.error(f"❌ Erreur find_next_journal_numero: {e}")
        # Retourner un default
        return f"{prefix}01"
