from core.models.models_tables import JournauxComptables

def get_id_journal_by_libelle(libelle,entreprise_id):
    """
    Retourne l'id du journal dont le type_journal contient 'ACH', 'Achats', 'achat', 'ACHAT', etc.
    (insensible à la casse, recherche partielle)
    Si plusieurs journaux correspondent, retourne le premier trouvé.
    Retourne None si aucun journal trouvé.
    """
    if not libelle or not entreprise_id:
        return None
    mots_cles = ["ach", "achat", "achats"]
    qs = JournauxComptables.objects.filter(entreprise_id=entreprise_id)
    for journal in qs:
        if journal.type_journal and any(mot in journal.type_journal.lower() for mot in mots_cles):
            return getattr(journal, 'id_journal', getattr(journal, 'id', None))
    return None

def get_id_journal_by_libelle_vente(libelle,entreprise_id):
    """
    Retourne l'id du journal dont le type_journal contient 'VEN', 'Vente', 'ventes', etc.
    (insensible à la casse, recherche partielle)
    Si plusieurs journaux correspondent, retourne le premier trouvé.
    Retourne None si aucun journal trouvé.
    """
    if not libelle or not entreprise_id:
        return None
    mots_cles = ["ven", "vente", "ventes"]
    qs = JournauxComptables.objects.filter(entreprise_id=entreprise_id)
    for journal in qs:
        if journal.type_journal and any(mot in journal.type_journal.lower() for mot in mots_cles):
            return getattr(journal, 'id_journal', getattr(journal, 'id', None))
    return None
