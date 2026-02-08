from Tva_operations.models import TvaDeclarationLignes
def insert_tva_declaration_ligne(tva_declaration_id, type_op, taux, total_ht, total_tva):
    """
    Insère une ligne dans la table tva_declaration_lignes via Django ORM.
    """
    try:
        ligne = TvaDeclarationLignes.objects.create(
            tva_declaration_id=tva_declaration_id,
            type_op=type_op,
            taux=taux,
            total_ht=total_ht,
            total_tva=total_tva
        )
        print(f"✅ Ligne TVA insérée avec succès (id={ligne.id})")
        return ligne.id
    except Exception as e:
        print("❌ Erreur lors de l'insertion :", e)
        return None
