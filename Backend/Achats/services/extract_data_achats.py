from datetime import date
from decimal import Decimal
from utils.TrackTimeOfFunctions import timing
from core.models.models_tables import Factures, ClientFournisseur, DocumentsImportes
from django.db.models import F

@timing
def extract_data_achats(entreprise_id):
    """
    Retourne la liste des factures d'achat d'une entreprise donnée (via ORM).
    """
    try:
        factures = (
            Factures.objects
            .filter(type_facture="achat", entreprise_id=entreprise_id)
            .select_related("tiers")
            .annotate(facture_id=F("id"))
            .order_by("-date_facture")
            .values(
                "facture_id",
                "date_facture",
                "numero_facture",
                "montant_ttc",
                "tiers__nom",
                "statut",
                "date_import",
                "montant_tva",
                "montant_ht",
                "categorie_id"
            )
        )

        data = []
        for f in factures:
            df = f.get("date_facture")
            di = f.get("date_import")
            data.append({
                "id": f.get("facture_id"),
                "date": df.strftime("%d/%m/%Y") if isinstance(df, date) else (df or ""),
                "libelle": f.get("numero_facture") or "",
                "montant": float(f.get("montant_ttc") or 0),
                "fournisseur": f.get("tiers__nom") or "",
                "status": f.get("statut") or "",
                "ajoute": di.strftime("%d/%m/%Y") if isinstance(di, date) else (di or ""),
                "tva": float(f.get("montant_tva") or 0),
                "ht": float(f.get("montant_ht") or 0),
                "categorie_id": f.get("categorie_id")
            })

        return data

    except Exception as e:
        print(f"❌ Erreur extract_data_achats (ORM) : {e}")
        return []



@timing
def extract_pdf_url_achats(entreprise_id):
    """
    Retourne les URLs des fichiers PDF des factures d'achat pour une entreprise donnée (ORM).
    """
    try:
        factures = (
            Factures.objects
            .filter(type_facture="achat", entreprise_id=entreprise_id)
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
        print(f"❌ Erreur extract_pdf_url_achats (ORM) : {e}")
        return None
