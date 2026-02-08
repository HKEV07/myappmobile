from Revision.Journaux.models import JournauxComptables

def get_journaux_for_entreprise(entreprise_id):
    """
    🔐 Returns ONLY the journals that belong to the specific enterprise.
    No global/shared journals to prevent cross-enterprise data leakage.
    """
    return (
        JournauxComptables.objects
        .filter(entreprise_id=entreprise_id)
        .order_by("code")
        .distinct()
    )
