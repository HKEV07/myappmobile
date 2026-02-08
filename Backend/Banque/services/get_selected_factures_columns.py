from core.models.models_tables import Factures
from django.db.models import F, Value ,CharField
from django.db.models.functions import Concat


def get_selected_factures_columns(entreprise_id):
    """
    Récupère les factures d'une entreprise avec certaines colonnes sélectionnées,
    en utilisant l'ORM Django.
    """
    try:
        # ✅ Filtrer les factures par entreprise
        factures = (
            Factures.objects
            .filter(entreprise_id=entreprise_id)
            .select_related("client", "tiers", "entreprise")
            .annotate(
                client_nom=Concat(
                    F("client__first_name"), 
                    Value(" "), 
                    F("client__last_name"), 
                    output_field=CharField()  # <- ajouté ici
                ),
                fournisseur_nom=F("tiers__nom"),
                entreprise_nom=F("entreprise__nom"),
            )
            .values(
                "id",
                "type_facture",
                "date_facture",
                "montant_ht",
                "montant_tva",
                "montant_ttc",
                "client_nom",
                "fournisseur_nom",
                "entreprise_nom",
            )
        )

        # ✅ Transformer en liste de dictionnaires Python natifs
        result = []
        for f in factures:
            result.append({
                "id": f["id"],
                "type_facture": f["type_facture"],
                "date_facture": f["date_facture"].isoformat() if f["date_facture"] else None,
                "montant_ht": float(f["montant_ht"]) if f["montant_ht"] is not None else None,
                "montant_tva": float(f["montant_tva"]) if f["montant_tva"] is not None else None,
                "montant_ttc": float(f["montant_ttc"]) if f["montant_ttc"] is not None else None,
                "client_nom": f["client_nom"],
                "fournisseur_nom": f["fournisseur_nom"],
                "entreprise_nom": f["entreprise_nom"],
            })

        print("✅ Factures extraites :", result)
        return result

    except Exception as e:
        print("❌ Erreur lors de la récupération :", e)
        return []
