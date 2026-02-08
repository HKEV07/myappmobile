from core.models.models_tables import ClientFournisseur

def get_tiers_id(fournisseur_nom, entreprise):
    """Récupère ou crée un client dans ClientFournisseur (type='client')."""
    fournisseur, created = ClientFournisseur.objects.get_or_create(
        entreprise=entreprise,
        nom=fournisseur_nom,
        type="client",
    )
    print(f"✅ {'Nouveau client créé' if created else 'Client trouvé'} avec ID : {fournisseur.id}")
    return fournisseur.id