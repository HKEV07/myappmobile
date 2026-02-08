from Tva_operations.models import TvaOperations
from core.models.models_tables import EcrituresComptables


def afficher_tva_deductible(year, month, tva_type, entreprise_id):
    try:
        if not entreprise_id:
            return []

        qs = (
            TvaOperations.objects
            .select_related("facture", "facture__tiers")
            .filter(
                facture__isnull=False,
                facture__entreprise_id=entreprise_id
            )
        )

        if year:
            qs = qs.filter(facture__date_facture__year=int(year))

        if month:
            qs = qs.filter(facture__date_facture__month=int(month))

        if tva_type:
            qs = qs.filter(type_op=tva_type)

        # ✅ charger les écritures en une seule requête
        ecritures = {
            e.facture_id: e
            for e in EcrituresComptables.objects
            .select_related("journal")
            .filter(facture_id__in=qs.values_list("facture_id", flat=True))
        }

        result = []

        for i, tva in enumerate(qs):
            facture = tva.facture
            ecriture = ecritures.get(facture.id)

            result.append({
                "id": i,
                "numeroEcriture": ecriture.id if ecriture else None,
                "numeroFacture": facture.numero_facture,
                "dateFacture": facture.date_facture.strftime("%Y-%m-%d") if facture.date_facture else None,
                "journal": ecriture.journal.type_journal if ecriture and ecriture.journal else None,
                "tiers": facture.tiers.nom if facture.tiers else None,
                "tauxTVA": float(tva.taux or 0),
                "montantHT": str(tva.montant_ht or 0),
                "tva": str(tva.tva or 0),
            })

        return result

    except Exception as e:
        print("❌ Erreur TVA :", e)
        return []
