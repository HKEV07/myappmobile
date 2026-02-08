from core.models.models_tables import Releve, DocumentsImportes

def extract_pdf_url_releves(entreprise_id=None):
    """
    Version ORM optimisée — récupère les URLs PDF des relevés bancaires d'une entreprise donnée.
    """
    try:
        if not entreprise_id:
            print("❌ Aucun entreprise_id fourni pour extract_pdf_url_releves")
            return []

        print(f"✅ Utilisation entreprise_id direct pour PDFs (relevés): {entreprise_id}")

        # 🔹 Requête ORM avec jointures
        releves = (
            Releve.objects
            .filter(compte_bancaire__entreprise_id=entreprise_id)
            .select_related("document")
            .order_by("-created_at")
            .values("document__chemin_stockage")
        )

        # 🔹 Conversion en format attendu
        data = [{"url": r["document__chemin_stockage"]} for r in releves if r["document__chemin_stockage"]]

        print(f"📄 Nombre de fichiers PDF trouvés : {len(data)}")
        return data

    except Exception as e:
        print(f"❌ Erreur lors de l'extraction PDFs : {e}")
        return None
