"""
Service pour trouver le prochain numéro de compte disponible
"""
from core.models.models_tables import PlanComptable
import logging

logger = logging.getLogger(__name__)


def find_next_compte_numero(classe, entreprise_id=None):
    """
    Trouve le prochain numéro de compte disponible dans une classe donnée.
    
    Args:
        classe: Classe comptable (ex: 5 pour comptes banque 51xxx)
        entreprise_id: ID de l'entreprise
    
    Returns:
        str: Le prochain code compte (ex: "514001")
    """
    try:
        # Chercher tous les comptes de cette classe
        classe_str = str(classe)
        query = PlanComptable.objects.filter(
            compte_principal__startswith=classe_str
        )
        
        if entreprise_id:
            query = query.filter(entreprise_id=entreprise_id)
        
        # Récupérer les comptes existants
        existing_comptes = list(query.values_list('compte_principal', flat=True))
        
        if not existing_comptes:
            # Premier compte de cette classe
            if classe == 5:
                next_compte = "514001"  # Comptes banque
            elif classe == 3:
                next_compte = "349701"  # Compte d'attente débiteur
            elif classe == 4:
                next_compte = "449701"  # Compte d'attente créditeur
            else:
                next_compte = f"{classe}00001"
            
            logger.info(f"✅ Prochain compte classe {classe}: {next_compte} (premier)")
            return next_compte
        
        # Convertir en nombres pour trouver le max
        numbers = []
        for compte in existing_comptes:
            try:
                # Enlever la classe et convertir
                num_part = int(compte[len(classe_str):])
                numbers.append(num_part)
            except ValueError:
                continue
        
        if numbers:
            next_num = max(numbers) + 1
        else:
            next_num = 1
        
        # Formater: classe + 5 chiffres
        next_compte = f"{classe_str}{str(next_num).zfill(5)}"
        logger.info(f"✅ Prochain compte classe {classe}: {next_compte}")
        return next_compte
        
    except Exception as e:
        logger.error(f"❌ Erreur find_next_compte_numero: {e}")
        # Retourner un default
        return f"{classe}00001"
