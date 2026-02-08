from Tva_operations.models import TvaDeclarations
def inserer_tva_declaration(
    societe_id: int,
    periode: str,
    annee: int,
    total_ht_collecte: float,
    total_tva_collecte: float,
    total_ht_deductible: float,
    total_tva_deductible: float,
    locked: bool = False
):
    """
    Insère une nouvelle déclaration TVA avec Django ORM.
    Le champ tva_due est calculé automatiquement.
    """
    try:
        tva_due = total_tva_collecte - total_tva_deductible

        declaration = TvaDeclarations.objects.create(
            societe_id=societe_id,
            periode=periode,
            annee=annee,
            total_ht_collecte=total_ht_collecte,
            total_tva_collecte=total_tva_collecte,
            total_ht_deductible=total_ht_deductible,
            total_tva_deductible=total_tva_deductible,
            tva_due=tva_due,
            locked=locked
        )

        print(f"✅ Déclaration TVA insérée avec ID: {declaration.id}")
        return declaration.id

    except Exception as e:
        print("❌ Erreur lors de l'insertion déclaration TVA :", e)
        return None
