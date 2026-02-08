from datetime import datetime
from Tva_operations.models.HistoriqueDeclarations import HistoriqueDeclarations

def insert_historique(
    entreprise_id,
    tva_declaration_id,
    date_action,
    utilisateur_id,
    action,
    commentaire,
    nom=None,
    annee=None,
    mois=None,
    regime=None
):
    """Insert a new historique record using Django ORM."""
    try:
        record = HistoriqueDeclarations.objects.create(
            tva_declaration_id=tva_declaration_id,
            date_action=date_action,
            utilisateur_id=utilisateur_id,
            action=action,
            commentaire=commentaire,
            nom=nom,
            periode=mois,
            annee=annee,
            regime=regime,
            societe_id=entreprise_id
        )
        print(f"✅ Donnée insérée avec succès (id={record.id})")
        return record.id
    except Exception as e:
        print("❌ Erreur :", e)
        return None



