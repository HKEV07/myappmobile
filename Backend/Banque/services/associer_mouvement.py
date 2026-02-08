from datetime import datetime
from django.db import transaction
from core.models.models_tables import MouvementsBancaires ,Factures ,PaiementsFactures
# from Banque.services. import insert_historique
from Banque.services.marquer_facture_payee import marquer_facture_payee
# from Utilisateurs.services.get_entreprise_id import get_entreprise_id
from Tva_operations.services.inserer_tva_operation import inserer_tva_operation
from Tva_operations.services.insert_historique import insert_historique
def associer_mouvement(categorie_front, note, statu, statu_m, current_user_id, paiement_facture_id, facture_id, id_m, entreprise_id, montant_justifie, montant_facture):
    """
    Met à jour le statut du mouvement bancaire associé à un paiement facture (version ORM).
    
    Args:
        montant_justifie: Montant justifié pour cette facture (pour déterminer si "payée" ou "partiellement payée")
        montant_facture: Montant total de la facture
    """
    try:
        print(f"🚀 Début associer_mouvement - paiement_id: {paiement_facture_id}, facture_id: {facture_id}")

        mouvement_id = id_m
        mouvement = MouvementsBancaires.objects.filter(id=mouvement_id).first()

        if not mouvement:
            print("❌ Mouvement bancaire introuvable.")
            return False

        print(f"🔍 Mouvement trouvé: {mouvement.id}")
        print(f"📊 Statut actuel: {mouvement.statut_rapprochement}")

        # 3) Mettre à jour BOTH statut fields
        mouvement.statut_rapprochement = statu_m
        mouvement.statut_validation = statu_m  # 🆕 Ajouter aussi statut_validation
        mouvement.categorie = categorie_front
        mouvement.ccommentaire = note
        mouvement.save(update_fields=["statut_rapprochement", "statut_validation", "categorie", "ccommentaire"])

        print("✅ Mouvement mis à jour")

        # 🆕 Déterminer le statut final de la facture basé sur montant justifié
        statut_facture = statu
        montant_facture_initial = montant_facture
        # Recalculer montant_facture en soustrayant la somme des montants déjà liés à cette facture (hors paiement courant)
        if facture_id is not None and montant_facture is not None:
            from django.db.models import Sum
            from decimal import Decimal
            paiements_lies = PaiementsFactures.objects.filter(facture_id=facture_id)
            if paiement_facture_id:
                paiements_lies = paiements_lies.exclude(id=paiement_facture_id)
            somme_liee = paiements_lies.aggregate(total=Sum('montant_paye'))['total'] or Decimal('0')
            # S'assurer que montant_facture est bien un Decimal
            montant_facture = Decimal(str(montant_facture))
            montant_facture = montant_facture - somme_liee
        # Si le montant justifié est inférieur au montant de la facture, c'est partiellement payée
        if montant_justifie is not None and montant_facture is not None:
            if montant_justifie < montant_facture:
                statut_facture = "partiellement payée"
            else:
                statut_facture = "payée"
        print(f"🔍 Statut final de la facture déterminé: {statut_facture}")
        print(f"🔍 Montant justifié: {montant_justifie}, Montant facture recalculé: {montant_facture} (initial: {montant_facture_initial})")
        # 6) Marquage facture payée
        if marquer_facture_payee(statut_facture, facture_id):
            societe_id = entreprise_id
            inserer_tva_operation(facture_id, societe_id)

            date_action = datetime.now()
            utilisateur_id = current_user_id
            print("Utilisateur ID pour historique:", utilisateur_id)
            action = "Création"
            commentaire = "Déclaration consolidée"
            # id_his = insert_historique(0, date_action, utilisateur_id, action, commentaire)
            id_his = insert_historique(
                        entreprise_id,       # ✔️ correct
                        0,                   # ✔️ tva_declaration_id
                        date_action,         # ✔️
                        utilisateur_id,      # ✔️
                        action,              # ✔️
                        commentaire          # ✔️
                    )


            print("📝 Historique enregistré id:", id_his)

        print(f"✅ Mouvement bancaire {mouvement_id} traité avec succès")
        return True

    except Exception as e:
        print(f"❌ Erreur dans associer_mouvement: {e}")
        return False