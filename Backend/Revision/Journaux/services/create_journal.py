from Revision.Journaux.models import JournauxComptables
from django.core.exceptions import ValidationError

def create_journal(entreprise_id, code, libelle, type_journal, compte_defaut=None):
    """
    Créer un journal comptable.
    
    Args:
        entreprise_id: ID de l'entreprise
        code: Code du journal
        libelle: Libellé du journal
        type_journal: Type de journal (GEN, BAN, etc.)
        compte_defaut: (optionnel) Objet PlanComptable pour les journaux BANQUE
    
    Returns:
        (journal, error): Tuple (objet journal ou None, message d'erreur ou None)
    """
    # Vérifier doublon
    if JournauxComptables.objects.filter(code=code, entreprise_id=entreprise_id).exists():
        return None, "Ce code de journal existe déjà"

    # Créer l'objet journal
    journal = JournauxComptables(
        code=code,
        libelle=libelle,
        type_journal=type_journal,
        entreprise_id=entreprise_id,
        compte_defaut=compte_defaut  # Assigner le compte_defaut AVANT de sauvegarder
    )
    
    # Sauvegarder (va appeler clean() avec le compte_defaut assigné)
    journal.save()
    return journal, None
