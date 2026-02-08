from decimal import Decimal
from core.models.models_tables import LignesEcritures
from django.db.models import Sum

def get_repartition_charges_par_categorie():
    categories_mapping = {
        'Achats et sous-traitance': ['611', '612', '613'],
        'Rémunérations et charges de personnel': ['617'],
        'Frais de fonctionnement': ['614'],
        'Impôts et taxes': ['616']
    }

    totals = {cat: Decimal('0') for cat in categories_mapping}

    comptes_codes = sum(categories_mapping.values(), [])

    lignes = LignesEcritures.objects.filter(
        compte_comptable__startswith=tuple(comptes_codes)
    )

    for cat, codes in categories_mapping.items():
        montant = lignes.filter(
            compte_comptable__startswith=tuple(codes)
        ).aggregate(total=Sum('debit'))['total'] or Decimal('0')
        totals[cat] = montant

    total_global = sum(totals.values()) or Decimal('1')

    result = []
    for cat in categories_mapping.keys():
        montant = totals[cat]
        pourcentage = round((montant / total_global) * 100, 2)
        result.append({
            "categorie": cat,
            "montant": float(montant),
            "pourcentage": pourcentage
        })

    return result


if __name__ == "__main__":
    repartition = get_repartition_charges_par_categorie()
    for categorie in repartition:
        print(f"{categorie['categorie']} : {categorie['montant']} DH ({categorie['pourcentage']}%)")
