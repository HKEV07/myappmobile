import json
from core.models.models_tables import Factures, PaiementsFactures, MouvementsBancaires

def get_facture(date_operation, libelle, montant, entreprise_id):
    """
    Récupère les factures associées à un mouvement bancaire pour une entreprise donnée.
    """

    # 🔹 Nettoyage et conversion du montant
    try:
        montant_value = float(montant)
    except (TypeError, ValueError) as e:
        print("Erreur conversion montant:", e)
        montant_value = None

    # 🔹 Requête ORM
    queryset = (
        PaiementsFactures.objects
        .select_related('facture', 'mouvement_bancaire')
        .filter(
            mouvement_bancaire__date_operation=date_operation,
            mouvement_bancaire__libelle=libelle,
            mouvement_bancaire__montant=montant_value,
            facture__entreprise=entreprise_id
        )
    )

    #   facture = models.ForeignKey(Factures, models.DO_NOTHING, blank=True, null=True)
    # mouvement_bancaire = models.ForeignKey(MouvementsBancaires, models.DO_NOTHING, blank=True, null=True)
    # montant_paye = models.DecimalField(max_digits=15, decimal_places=2, blank=True, null=True)
    # date_paiement = models.DateField(blank=True, null=True)
    # mode_paiement = models.CharField(max_length=50, blank=True, null=True)


    # 🔹 Transformation en liste de dict
    result = []
    for pf in queryset:
        mb = pf.mouvement_bancaire
        f = pf.facture
        result.append({
            "id_f": f.id,
            "Montant Facture": float(f.montant_ttc) if f.montant_ttc is not None else None,
            "Date Paiement": pf.date_paiement.strftime("%Y-%m-%d") if pf.date_paiement else None,
            "Libellé Mouvement": mb.libelle,
            "Montant Mouvement": float(mb.montant) if mb.montant is not None else None,
            "Paiements facture id": pf.id,
        })

    print("les données de get_facture (ORM) :", result)

    return json.dumps(result, ensure_ascii=False, indent=2)
