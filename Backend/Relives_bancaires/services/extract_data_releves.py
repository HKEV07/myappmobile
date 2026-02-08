from datetime import date
from decimal import Decimal
from django.db.models import Sum
from core.models.models_tables import ComptesBancaires , Releve


def extract_data_releves(entreprise_id):
    """
    Version ORM : retourne les relevés bancaires avec les informations demandées.
    """
    try:
        print(f"✅ Entreprise trouvée automatiquement pour l'utilisateur : {entreprise_id}")

        # 🔹 Récupérer les relevés liés à l’entreprise
        releves = (
            Releve.objects
            .filter(compte_bancaire__entreprise_id=entreprise_id)
            .select_related("compte_bancaire")
            .values(
                "id",
                "compte_bancaire__nom_banque",
                "date_init",
                "date_end",
                "solde_init",
                "solde_end",
                "document_id"
            )
            .order_by("-created_at")
        )

        # 🔹 Formater les résultats
        data = []
        for r in releves:
            data.append({
                "id": r["id"],
                "Nom de la Banque": r["compte_bancaire__nom_banque"],
                "Date début": (
                    r["date_init"].strftime("%d/%m/%Y")
                    if isinstance(r["date_init"], date)
                    else r["date_init"]
                ),
                "Date fin": (
                    r["date_end"].strftime("%d/%m/%Y")
                    if isinstance(r["date_end"], date)
                    else r["date_end"]
                ),
                "Solde début": float(r["solde_init"]) if isinstance(r["solde_init"], Decimal) else r["solde_init"],
                "Solde fin": float(r["solde_end"]) if isinstance(r["solde_end"], Decimal) else r["solde_end"],
                "Document ID": r["document_id"],
            })

        print(f"✅ Nombre de relevés récupérés : {len(data)}")
        return data

    except Exception as e:
        print(f"❌ Erreur lors de l'extraction simple : {e}")
        return None
