from django.db.models import Max, Sum, F, Value, DecimalField
from django.db.models.functions import Coalesce
from core.models.models_tables import Immobilisations, AmortissementsPrevisionnels, Factures

def get_immobilisations_valides(entreprise_id):
    """
    Récupère toutes les immobilisations 'En cours' avec leurs amortissements cumulés et VNC.
    """
    immobilisations = (
        Immobilisations.objects
        .filter(statut='En cours', facture__entreprise_id=entreprise_id)
        .annotate(
            amort_cumule=Coalesce(Max('amortissementsprevisionnels__cumule'), Value(0), output_field=DecimalField(max_digits=12, decimal_places=2)),
            amort_exercice=Coalesce(Sum('amortissementsprevisionnels__montant'), Value(0), output_field=DecimalField(max_digits=12, decimal_places=2)),
            vnc=Coalesce(
                Max('amortissementsprevisionnels__valeur_nette'),
                F('valeur_origine'),
                output_field=DecimalField(max_digits=12, decimal_places=2)
            )
        )
    )

    results = []
    for imm in immobilisations:
        results.append({
            "id": imm.id,
            "Classe": imm.classe,
            "Libellé": imm.libelle,
            "DateMES": imm.date_mise_en_service.strftime("%Y-%m-%d") if imm.date_mise_en_service else None,
            "Durée": imm.duree,
            "Méthode": imm.methode,
            "Comptes": f"{imm.compte_immobilisation} / {imm.compte_amortissement} / {imm.compte_dotation}",
            "Statut": imm.statut,
            "Valeur": float(imm.valeur_origine) if imm.valeur_origine else 0,
            "AmortCumule": float(imm.amort_cumule),
            "AmortExercice": float(imm.amort_exercice),
            "VNC": float(imm.vnc) if imm.vnc is not None else 0.0,
        })

    return results
