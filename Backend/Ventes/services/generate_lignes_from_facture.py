from core.models.models_tables import Factures, EcrituresComptables, ClientFournisseur, PlanComptable

def generate_lignes_from_facture_vente(facture_id):
    """
    Génère les lignes comptables pour une facture de vente (version Django ORM).
    Retourne une liste de dicts:
    id_ligne | id_ecriture | compte_comptable | debit | credit | tiers_id | libelle_ligne
    """

    lignes = []
    try:
        # 🔹 1. Get facture + écriture liée
        facture = (
            Factures.objects
            .select_related("entreprise", "exercice")
            .filter(id=facture_id)
            .first()
        )

        if not facture:
            print(f"❌ Pas de facture trouvée pour id = {facture_id}")
            return []

        # ⚠️ Correction ici : utiliser facture_id
        ecriture = EcrituresComptables.objects.filter(facture_id=facture.id).first()
        if not ecriture:
            print(f"❌ Aucune écriture comptable trouvée pour la facture {facture_id}")
            return []

        tiers_id = facture.tiers_id
        categorie_id = facture.categorie_id
        montant_ht = facture.montant_ht or 0
        montant_tva = facture.montant_tva or 0
        montant_ttc = facture.montant_ttc or 0
        id_ecriture = ecriture.id

        # 🔹 2. Get client name
        client = ClientFournisseur.objects.filter(id=tiers_id).first()
        libelle_client = client.nom if client else "Client inconnu"

        # 🔹 3. Get compte_principal from PlanComptable
        plan_compte = PlanComptable.objects.filter(id_categorie=categorie_id).first()
        compte_principal = plan_compte.compte_principal if plan_compte else None

        # 🔹 4. Get libelle from EcrituresComptables or default
        libelle_vente = ecriture.libelle or "Vente Marchandises"

        # --- Ligne 1: Client (compte 3421) - Débit TTC
        lignes.append({
            "id_ecriture": id_ecriture,
            "compte_comptable": 3421,
            "debit": montant_ttc,
            "credit": 0,
            "tiers_id": tiers_id,
            "libelle_ligne": libelle_client,
        })

        # --- Ligne 2: TVA collectée (compte 4457) - Crédit TVA
        lignes.append({
            "id_ecriture": id_ecriture,
            "compte_comptable": 4457,
            "debit": 0,
            "credit": montant_tva,
            "tiers_id": None,
            "libelle_ligne": "TVA collectée",
        })

        # --- Ligne 3: Vente (compte principal) - Crédit HT
        lignes.append({
            "id_ecriture": id_ecriture,
            "compte_comptable": compte_principal,
            "debit": 0,
            "credit": montant_ht,
            "tiers_id": None,
            "libelle_ligne": libelle_vente,
        })

        print(f"✅ Lignes générées pour la facture {facture_id} :")
        for ligne in lignes:
            print(ligne)

        return lignes

    except Exception as e:
        print(f"❌ Erreur lors de la génération des lignes : {e}")
        return []
