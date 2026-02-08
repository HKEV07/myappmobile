from decimal import Decimal
from core.models.models_tables import Factures, EcrituresComptables, PlanComptable

def generate_lignes_from_facture_achat(facture_id):
    """
    Génère les lignes comptables pour une facture d'achat.
    Retourne une liste de dicts:
    id_ecriture | compte_comptable | debit | credit | tiers_id | libelle_ligne
    """
    lignes = []

    try:
        # 1. Récupérer la facture
        facture = Factures.objects.select_related(
            'tiers', 'exercice'
        ).filter(id=facture_id).first()
        if not facture:
            print(f"❌ Pas de facture trouvée pour id = {facture_id}")
            return []

        # 2. Récupérer l'écriture comptable associée
        ecriture = EcrituresComptables.objects.filter(facture_id=facture.id).first()
        if not ecriture:
            print(f"❌ Pas d'écriture comptable trouvée pour facture id = {facture_id}")
            return []

        # 3. Libellé du fournisseur
        libelle_client = facture.tiers.nom if facture.tiers else "Fournisseur inconnu"

        # 4. Compte principal depuis le plan comptable de la catégorie
        compte_principal = None
        if facture.categorie_id:
            plan = PlanComptable.objects.filter(id_categorie=facture.categorie_id).first()
            if plan:
                compte_principal = plan.compte_principal

        # 5. Libellé de l'écriture
        libelle_achat = ecriture.libelle if ecriture.libelle else "Achat Marchandises"

        # 6. Ligne 1: Fournisseur (compte 4411) - Crédit TTC
        lignes.append({
            "id_ecriture": ecriture.id,
            "compte_comptable": 4411,
            "debit": Decimal('0.00'),
            "credit": facture.montant_ttc or Decimal('0.00'),
            "tiers_id": facture.tiers.id if facture.tiers else None,
            "libelle_ligne": libelle_client
        })

        # 7. Ligne 2: TVA déductible achat (compte 4456) - Débit TVA
        lignes.append({
            "id_ecriture": ecriture.id,
            "compte_comptable": 4456,
            "debit": facture.montant_tva or Decimal('0.00'),
            "credit": Decimal('0.00'),
            "tiers_id": facture.tiers.id if facture.tiers else None,
            "libelle_ligne": "TVA déductible achat"
        })

        # 8. Ligne 3: Achat (compte principal de la catégorie) - Débit HT
        if compte_principal:
            lignes.append({
                "id_ecriture": ecriture.id,
                "compte_comptable": compte_principal,
                "debit": facture.montant_ht or Decimal('0.00'),
                "credit": Decimal('0.00'),
                "tiers_id": facture.tiers.id if facture.tiers else None,
                "libelle_ligne": libelle_achat
            })

    except Exception as e:
        print(f"❌ Erreur lors de la génération des lignes: {e}")
    
    return lignes



