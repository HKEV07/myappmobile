from decimal import Decimal
from datetime import date
from core.models.models_tables import Factures, DocumentsImportes

def extract_pdf_url_factures(type_facture=None, entreprise_id=None):
    """
    Retourne les URLs des PDFs associés aux factures d'une entreprise
    pour un type de facture donné.
    """

    if not entreprise_id:
        print("❌ entreprise_id manquant")
        return []

    try:
        # 🔹 Filtrage des factures
        queryset = Factures.objects.filter(entreprise_id=entreprise_id)
        if type_facture:
            queryset = queryset.filter(type_facture=type_facture)
        queryset = queryset.order_by('-date_facture')

        # 🔹 Préparer la liste des URLs
        data = []
        for f in queryset.select_related('doc'):
            url = f.doc.chemin_stockage if f.doc else None
            data.append({'url': url})

        print(data)
        return data

    except Exception as e:
        print(f"❌ Erreur lors de l'extraction des URLs de factures : {e}")
        return []
