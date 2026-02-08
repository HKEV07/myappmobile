from datetime import date
from decimal import Decimal
from utils.TrackTimeOfFunctions import timing
from core.models.models_tables import Factures, ClientFournisseur, DocumentsImportes

from django.db.models import F


# @timing
# def extract_data_ventes(entreprise_id):
#     try:
#         factures = (
#             Factures.objects
#             .filter(type_facture="vente", entreprise_id=entreprise_id)
#             .select_related("client")
#             .order_by("-date_facture")
#             .values(
#                 "numero_facture",
#                 "statut",
#                 "montant_ttc",
#                 "montant_ht",
#                 "montant_tva",
#                 "date_facture",
#                 "date_import",
#                 "client__company_name",
#                 "client__first_name",
#                 "client__last_name",
#             )
#         )

#         data = []
#         for f in factures:

#             # ---- FIXED CLIENT NAME LOGIC ----
#             first = f["client__first_name"] or ""
#             last = f["client__last_name"] or ""
#             company = f["client__company_name"]

#             if company:
#                 client_name = company
#             elif first or last:
#                 client_name = f"{first} {last}".strip()
#             else:
#                 client_name = None

#             row = {
#                 "N° FACTURE": f["numero_facture"],
#                 "Status": f["statut"],
#                 "Montant": float(f["montant_ttc"]) if isinstance(f["montant_ttc"], Decimal) else f["montant_ttc"],
#                 "Montant HT": float(f["montant_ht"]) if isinstance(f["montant_ht"], Decimal) else f["montant_ht"],
#                 "Montant TVA": float(f["montant_tva"]) if isinstance(f["montant_tva"], Decimal) else f["montant_tva"],
#                 "Client": client_name,
#                 "Date": f["date_import"].strftime("%d/%m/%Y") if isinstance(f["date_import"], date) else f["date_import"],
#                 "date_facture": f["date_facture"].strftime("%d/%m/%Y") if isinstance(f["date_facture"], date) else f["date_facture"],
#             }
#             data.append(row)

#         return data

#     except Exception as e:
#         print(f"❌ extract_data_ventes ERROR : {e}")
#         return None

@timing
def extract_data_ventes(entreprise_id):
    try:
        factures = (
            Factures.objects
            .filter(type_facture="vente", entreprise_id=entreprise_id)
            .select_related("client", "doc")
            .annotate(facture_id=F("id"))
            .order_by("-date_facture")
            .values(
                "facture_id",
                "numero_facture",
                "statut",
                "montant_ttc",
                "montant_ht",
                "montant_tva",
                "date_import",
                "date_facture",
                "client__first_name",
                "client__last_name",
                "client__company_name",
                "doc__chemin_stockage",
                "categorie_id"
            )
        )

        data = []
        for f in factures:

            # --- FIXED CLIENT NAME LOGIC ---
            first = f.get("client__first_name") or ""
            last = f.get("client__last_name") or ""
            company = f.get("client__company_name")

            if company:
                client_name = company
            elif first or last:
                client_name = f"{first} {last}".strip()
            else:
                client_name = "Client inconnu"

            # --- Construction de l'objet final ---
            row = {
                # Champs existants (avec mêmes noms)
                "id": f["facture_id"],
                "N° FACTURE": f["numero_facture"],
                "Status": f["statut"],
                "Montant": float(f["montant_ttc"]) if isinstance(f["montant_ttc"], Decimal) else f["montant_ttc"],
                "Montant HT": float(f["montant_ht"]) if isinstance(f["montant_ht"], Decimal) else f["montant_ht"],
                "Montant TVA": float(f["montant_tva"]) if isinstance(f["montant_tva"], Decimal) else f["montant_tva"],
                "Client": client_name,
                "Date": f["date_import"].strftime("%d/%m/%Y") if isinstance(f["date_import"], date) else f["date_import"],
                "date_facture": f["date_facture"].strftime("%d/%m/%Y") if isinstance(f["date_facture"], date) else f["date_facture"],
                "categorie_id": f.get("categorie_id")
            }

            # --- Ajouter le PDF URL si disponible ---
            if f.get("doc__chemin_stockage"):
                row["url"] = f["doc__chemin_stockage"]

            data.append(row)

        return data

    except Exception as e:
        print(f"❌ extract_data_ventes_complete ERROR : {e}")
        return None


@timing
def extract_pdf_url_ventes(entreprise_id):
    """
    Retourne les URLs des fichiers PDF des factures d'vente pour une entreprise donnée (ORM).
    """
    try:
        factures = (
            Factures.objects
            .filter(type_facture="vente", entreprise_id=entreprise_id)
            .select_related("doc")  # jointure documents_importes
            .order_by("-date_facture")
            .values("doc__chemin_stockage")
        )

        data = [
            {"url": f["doc__chemin_stockage"]}
            for f in factures if f["doc__chemin_stockage"]
        ]

        return data

    except Exception as e:
        print(f"❌ Erreur extract_pdf_url_ventes (ORM) : {e}")
        return None
