from django.utils import timezone
from core.models.models_tables import Devis, PaiementsEffectues
from django.db.models import Sum


def verifier_et_mettre_a_jour_statut_devis(devis_id):
    """
    Vérifie si le devis est entièrement payé ou partiellement payé,
    met à jour son statut ET l'encaisse avec Django ORM.
    """
    try:
        # 1️⃣ Vérifier si le devis existe
        try:
            devis = Devis.objects.get(id=devis_id)
        except Devis.DoesNotExist:
            print(f"❌ Devis {devis_id} introuvable")
            return False

        montant_total_devis = float(devis.montant_ttc or 0)

        # 2️⃣ Calculer les paiements effectués
        total_paiements = (
            PaiementsEffectues.objects
            .filter(devis_id=devis_id)
            .aggregate(total=Sum("montant"))
            .get("total") or 0
        )
        total_paiements = float(total_paiements)

        # ⭐ MISE À JOUR CRITIQUE : Toujours mettre à jour l'encaisse
        devis.encaisse = total_paiements

        # 3️⃣ Déterminer le statut
        statut_modifie = False
        if total_paiements >= montant_total_devis and montant_total_devis > 0:
            nouveau_statut = "Payé"
            if devis.statut != nouveau_statut:
                devis.statut = nouveau_statut
                statut_modifie = True
        elif total_paiements > 0:
            nouveau_statut = "Partiellement payé"
            if devis.statut != nouveau_statut:
                devis.statut = nouveau_statut
                statut_modifie = True

        # 4️⃣ Sauvegarder les changements (encaisse est TOUJOURS mise à jour)
        devis.date_modification = timezone.now()
        if statut_modifie:
            devis.save(update_fields=["encaisse", "statut", "date_modification"])
            print(
                f"✔ Devis {devis_id} mis à jour : "
                f"Statut={devis.statut}, Encaisse={total_paiements}/{montant_total_devis} MAD"
            )
        else:
            devis.save(update_fields=["encaisse", "date_modification"])
            print(
                f"✔ Encaisse du devis {devis_id} mise à jour : "
                f"{total_paiements}/{montant_total_devis} MAD"
            )

        return True

    except Exception as e:
        print(f"❌ Erreur lors de la mise à jour du devis {devis_id} : {e}")
        import traceback
        traceback.print_exc()
        return False
