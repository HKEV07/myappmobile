from django.utils import timezone
from core.models.models_tables import MouvementsBancaires, PaiementsFactures, Factures, EcrituresComptables, LignesEcritures, PlanComptable
from Utilisateurs.models import UtilisateursEntreprises
from Tva_operations.services.inserer_tva_operation import inserer_tva_operation
from Tva_operations.services.insert_historique import insert_historique
from .marquer_facture_payee import marquer_facture_payee
import logging

logger = logging.getLogger(__name__)

def update_statut_rapprochement(current_user_id, email, id_f, new_status="Done"):
    """
    Met à jour le statut_rapprochement dans mouvements_bancaires
    et marque la facture correspondante comme payée.
    
    ✅ NOUVEAU: Après rapprochement, met à jour les écritures comptables
    - Remplace le compte d'attente par le compte définitif de la facture
    - Maintient la traçabilité (mouvement ↔ écriture ↔ facture)
    """
    try:
        # 1️⃣ Récupération de l'entreprise liée à l'utilisateur
        ue = UtilisateursEntreprises.objects.filter(user__email=email).first()
        if not ue:
            logger.warning("⚠️ Aucun ID d'entreprise trouvé pour cet utilisateur")
            return False
        entreprise_id = ue.entreprise_id
        logger.info(f"✅ Utilisation entreprise_id : {entreprise_id}")

        # 2️⃣ Récupération du mouvement bancaire associé à la facture
        paiement = PaiementsFactures.objects.filter(
            facture_id=id_f, 
            mouvement_bancaire__compte_bancaire__entreprise_id=entreprise_id
        ).select_related('mouvement_bancaire', 'facture').first()
        
        if not paiement:
            logger.warning("⚠️ Aucun mouvement bancaire trouvé avec les critères donnés.")
            return False

        mouvement = paiement.mouvement_bancaire
        facture = paiement.facture
        
        # Marquer le mouvement comme rapproché
        mouvement.statut_rapprochement = new_status
        mouvement.save(update_fields=['statut_rapprochement'])
        logger.info(f"✅ Mouvement bancaire mis à jour (id={mouvement.id}), nouveau statut={mouvement.statut_rapprochement}")

        # 3️⃣ ✅ Mettre à jour les écritures comptables associées
        # Remplacer le compte d'attente par le compte définitif de la facture
        try:
            ecriture = EcrituresComptables.objects.filter(mouvement_id=mouvement.id).first()
            if ecriture:
                # Récupérer le compte principal depuis la catégorie de la facture
                compte_definif = None
                if facture.categorie_id:
                    plan = PlanComptable.objects.filter(id_categorie=facture.categorie_id).first()
                    if plan:
                        compte_definif = plan.compte_principal
                
                if compte_definif:
                    # Trouver les lignes d'écriture avec le compte d'attente
                    lignes = LignesEcritures.objects.filter(id_ecriture=ecriture.id)
                    
                    for ligne in lignes:
                        # ✅ Remplacer UNIQUEMENT les comptes d'attente (449700 ou 349700)
                        # ⚠️ Garder le compte banque 514xxx en contre-partie
                        compte_str = str(ligne.compte_comptable)
                        if compte_str in ['449700', '349700']:
                            old_compte = ligne.compte_comptable
                            ligne.compte_comptable = compte_definif
                            ligne.save(update_fields=['compte_comptable'])
                            logger.info(
                                f"✅ Ligne écriture mise à jour: "
                                f"{old_compte} → {compte_definif} "
                                f"(facture={facture.numero}, catégorie_id={facture.categorie_id})"
                            )
                else:
                    logger.warning(
                        f"⚠️ Aucun compte définitif trouvé pour la facture {facture.numero} "
                        f"(catégorie_id={facture.categorie_id})"
                    )
        except Exception as e:
            logger.warning(f"⚠️ Erreur lors de la mise à jour des écritures: {e}")
            # Continuer même si la mise à jour échoue

        # 4️⃣ Marquer la facture comme payée
        marquer_facture_payee("payée", facture.id)
        tva_declaration_id = inserer_tva_operation(facture.id, entreprise_id)

        # 5️⃣ Historique
        date_action = timezone.now()
        action = "Création"
        commentaire = "Déclaration consolidée"
        id_his = insert_historique(entreprise_id, tva_declaration_id, date_action, current_user_id, action, commentaire)
        logger.info(f"l'id de la table historique_declarations est : {id_his}")

        return True

    except Exception as e:
        logger.error(f"❌ Erreur lors de la mise à jour : {e}")
        return False
