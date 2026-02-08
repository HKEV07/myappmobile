from django.db.models import Sum
from django.utils.timezone import now

from core.models.models_tables import FacturationFacture, PaiementsEffectuesFacture


def verifier_et_mettre_a_jour_facture(facture_numero: str) -> bool:
    """
    Met à jour le statut d'une facture en fonction des paiements effectués.
    Version Django ORM.
    """
    try:
        print(f"🔄 Vérification et mise à jour de la facture {facture_numero}...")

        # --- 1. Charger la facture ---
        facture = (
            FacturationFacture.objects
            .filter(numero=facture_numero)
            .first()
        )

        if not facture:
            print(f"❌ Facture {facture_numero} non trouvée")
            return False

        montant_total = float(facture.montant_ttc or 0)
        statut_actuel = facture.statut

        # --- 2. Calculer le total payé ---
        total_paye = (
            PaiementsEffectuesFacture.objects
            .filter(facture_numero=facture_numero)
            .aggregate(total=Sum("montant"))
            .get("total") or 0
        )
        total_paye = float(total_paye)

        print(f"💰 Facture {facture_numero}: Total payé = {total_paye}, Montant total = {montant_total}")

        # --- 3. Déterminer le nouveau statut ---
        if total_paye >= montant_total:
            nouveau_statut = "Payée"
            print("✅ Facture complètement payée → statut 'Payée'")
        elif total_paye > 0:
            nouveau_statut = "Partiellement payée"
            print("🟡 Facture partiellement payée → statut 'Partiellement payée'")
        else:
            nouveau_statut = "En attente"
            print("🟠 Aucun paiement → statut 'En attente'")

        # --- 4. Mettre à jour si changement ---
        if nouveau_statut != statut_actuel:
            facture.statut = nouveau_statut
            facture.date_modification = now()
            facture.save(update_fields=["statut", "date_modification"])

            print(f"✅ Facture {facture_numero} mise à jour: {statut_actuel} → {nouveau_statut}")
        else:
            print(f"ℹ️ Statut inchangé pour {facture_numero}: {statut_actuel}")

        return True

    except Exception as e:
        print(f"❌ Erreur mise à jour facture: {e}")
        import traceback
        traceback.print_exc()
        return False
