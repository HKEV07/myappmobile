from core.models.models_tables import PaiementsFactures, Factures, MouvementsBancaires
from Utilisateurs.models import UtilisateursEntreprises

def assigned_paiement_to_invoice(email, id_ff, date_operation, montant, libelle, date_paiement, entreprise_id=None):
    """
    Insère un paiement en liant une facture et un mouvement bancaire (version ORM).
    """

    # 1) Trouver entreprise de l'utilisateur
    ue = UtilisateursEntreprises.objects.filter(user__email=email).first()
    if not ue:
        raise ValueError(f"Aucune entreprise associée à l'utilisateur {email}")

    if not entreprise_id:
        entreprise_id = ue.entreprise_id

    # 2) Récupérer facture - chercher par ID en priorité (id_ff peut être un numéro ou un ID)
    facture = None
    
    # D'abord essayer comme ID numérique
    try:
        facture_id = int(id_ff)
        facture = Factures.objects.filter(id=facture_id, entreprise_id=entreprise_id).first()
        if facture:
            print(f"✅ Facture trouvée par ID: {facture_id}")
    except (ValueError, TypeError):
        pass
    
    # Si pas trouvé, essayer par numero_facture (string)
    if not facture:
        facture = Factures.objects.filter(numero_facture=str(id_ff), entreprise_id=entreprise_id).first()
        if facture:
            print(f"✅ Facture trouvée par numero_facture: {id_ff}")
    
    if not facture:
        # Debug: afficher toutes les factures de cette entreprise
        all_factures = Factures.objects.filter(entreprise_id=entreprise_id).values_list('numero_facture', 'id', flat=False)
        print(f"❌ Factures existantes pour entreprise {entreprise_id}: {list(all_factures)}")
        raise ValueError(f"Facture {id_ff} introuvable pour entreprise {entreprise_id}.")

    # 3) Récupérer mouvement bancaire correspondant
    mouvement = MouvementsBancaires.objects.filter(
        date_operation=date_operation,
        montant=montant,
        libelle=libelle,
        compte_bancaire__entreprise_id=entreprise_id
    ).first()

    if not mouvement:
        raise ValueError(
            f"Mouvement bancaire introuvable : {libelle} | {montant} | {date_operation}"
        )

    # 4) Insérer le paiement
    paiement = PaiementsFactures.objects.create(
        facture=facture,
        mouvement_bancaire=mouvement,
        montant_paye=montant,
        date_paiement=date_paiement
    )

    print("✅ Paiement enregistré avec succès")
    return paiement.id, mouvement.id
