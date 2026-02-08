from django.db.models import F
from core.models.models_tables import EcrituresComptables, LignesEcritures  # adapte selon ton projet

def get_second_ligne_by_facture(facture_id: int):
    try:
        # On récupère l'écriture liée à la facture *et qui a un mouvement relié*
        ecriture = (
            EcrituresComptables.objects
            .filter(facture_id=facture_id, mouvement_id__isnull=False)
            .first()
        )

        if not ecriture:
            return None

        # On récupère **la deuxième ligne** liée à cette écriture
        lignes = (
            LignesEcritures.objects
            .filter(id_ecriture=ecriture.id)
            .order_by("id")[1:2]   # OFFSET 1 LIMIT 1 en ORM
        )

        if not lignes:
            return None

        ligne = lignes[0]

        return {
            "id": ligne.id,
            "id_ecriture": ligne.id_ecriture_id,
            "compte_comptable": ligne.compte_comptable,
            "libelle_ligne": ligne.libelle_ligne,
            "debit": float(ligne.debit) if ligne.debit else 0.0,
            "credit": float(ligne.credit) if ligne.credit else 0.0,
            "tiers_id": ligne.tiers_id,
        }

    except Exception as e:
        print(f"❌ Erreur ORM: {e}")
        return None
