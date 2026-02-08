from core.models.models_tables import MouvementsBancaires  # adapte le chemin selon ton app
from django.db.models import F

def get_selected_mouvements_bancaires_columns(entreprise_id):
    """
    Récupère les mouvements bancaires liés à une entreprise donnée,
    en sélectionnant uniquement certaines colonnes.
    """
    try:
        mouvements = (
            MouvementsBancaires.objects
            .filter(compte_bancaire__entreprise_id=entreprise_id)
            .select_related("compte_bancaire")
            .values(
                "id",
                "date_operation",
                "montant",
                "libelle",
                "type_operation",
                "sens"
            )
        )

        # Conversion en liste de dictionnaires Python natifs
        result = []
        for m in mouvements:
            result.append({
                "id": m["id"],
                "date_operation": m["date_operation"].isoformat() if m["date_operation"] else None,
                "montant": float(m["montant"]) if m["montant"] is not None else None,
                "libelle": m["libelle"],
                "type_operation": m["type_operation"],
                "sens": m["sens"],
            })

        print(f"✅ {len(result)} mouvements trouvés pour l'entreprise {entreprise_id}")
        return result

    except Exception as e:
        print("❌ Erreur lors de la récupération dans mouvements_bancaires :", e)
        return []
