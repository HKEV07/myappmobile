from core.models.models_tables import MouvementsBancaires, EcrituresComptables, PaiementsFactures, Factures, Entreprises, Bank, JournauxComptables, PlanComptable
import logging

logger = logging.getLogger(__name__)

def generate_ecritures_for_insert_by_mouvement(mouvement_id):
    """
    Génère les lignes comptables pour un mouvement spécifique.
    
    ✅ NOUVEAU: Utilise les comptes d'attente depuis la config Entreprises
    - compte_attente_crediteur (classe 44) pour les entrées
    - compte_attente_debiteur (classe 34) pour les sorties
    """
    try:
        # Récupérer le mouvement avec relations
        mouvement = MouvementsBancaires.objects.select_related(
            'compte_bancaire'
        ).filter(id=mouvement_id).first()
        
        if not mouvement:
            logger.warning(f"⚠️ Mouvement {mouvement_id} introuvable")
            return []

        # Récupérer l'écriture associée
        ecriture = EcrituresComptables.objects.filter(mouvement_id=mouvement.id).first()
        if not ecriture:
            logger.warning(f"⚠️ Écriture pour mouvement {mouvement_id} introuvable")
            return []

        # Récupérer tiers_id si existe
        paiement = PaiementsFactures.objects.select_related('facture').filter(
            mouvement_bancaire_id=mouvement.id
        ).first()
        tiers_id = paiement.facture.tiers_id if paiement else None

        # ✅ NOUVEAU: Récupérer les comptes d'attente depuis Entreprises
        # Accéder à l'entreprise via compte_bancaire
        entreprise = mouvement.compte_bancaire.entreprise
        compte_attente_crediteur = entreprise.compte_attente_crediteur or "449700"
        compte_attente_debiteur = entreprise.compte_attente_debiteur or "349700"
        
        logger.info(
            f"📊 Générant écritures pour mouvement {mouvement_id}\n"
            f"   - Compte banque: {mouvement.compte_bancaire.iban}\n"
            f"   - Compte attente créditeur: {compte_attente_crediteur}\n"
            f"   - Compte attente débiteur: {compte_attente_debiteur}"
        )

        # ✅ Récupérer le compte bancaire 514xxx depuis le journal BAN de l'entreprise
        compte_banque_numero = "514000"  # Défaut
        try:
            # Chercher le journal BAN pour cette entreprise
            journal_ban = JournauxComptables.objects.filter(
                code="BAN",
                entreprise_id=entreprise.id
            ).first()
            
            if journal_ban:
                # Récupérer le compte par défaut du journal (PlanComptable)
                if journal_ban.compte_defaut:
                    compte_banque_numero = journal_ban.compte_defaut.compte_principal
                    logger.info(f"   - Compte bancaire trouvé via journal BAN: {compte_banque_numero}")
                else:
                    logger.warning(f"   - Journal BAN n'a pas de compte_defaut, utilise défaut: {compte_banque_numero}")
            else:
                logger.warning(f"   - Pas de journal BAN trouvé pour entreprise {entreprise.id}, utilise défaut: {compte_banque_numero}")
        except Exception as e:
            logger.warning(f"   - Erreur lors de la récupération du compte BAN: {e}, utilise défaut: {compte_banque_numero}")
        
        logger.info(f"   - Compte bancaire utilisé: {compte_banque_numero}")
        
        lignes = []
        
        if mouvement.sens == "CREDIT":
            # ENTRÉE: Argent rentre à la banque
            # Débit 514xxx / Crédit 449701 (attente créditeur)
            lignes.append({
                "id_ecriture": ecriture.id,
                "compte_comptable": compte_banque_numero,  # 514xxx
                "debit": mouvement.montant,
                "credit": 0,
                "tiers_id": tiers_id,
                "libelle_ligne": mouvement.compte_bancaire.nom_banque
            })
            lignes.append({
                "id_ecriture": ecriture.id,
                "compte_comptable": compte_attente_crediteur,  # ✅ Dynamique
                "debit": 0,
                "credit": mouvement.montant,
                "tiers_id": tiers_id,
                "libelle_ligne": mouvement.libelle
            })
            logger.info(f"✅ CREDIT: Débit {compte_banque_numero} / Crédit {compte_attente_crediteur}")
            
        elif mouvement.sens == "DEBIT":
            # SORTIE: Argent sort de la banque
            # Crédit 514xxx / Débit 349701 (attente débiteur)
            lignes.append({
                "id_ecriture": ecriture.id,
                "compte_comptable": compte_banque_numero,  # 514xxx
                "debit": 0,
                "credit": mouvement.montant,
                "tiers_id": tiers_id,
                "libelle_ligne": mouvement.compte_bancaire.nom_banque
            })
            lignes.append({
                "id_ecriture": ecriture.id,
                "compte_comptable": compte_attente_debiteur,  # ✅ Dynamique
                "debit": mouvement.montant,
                "credit": 0,
                "tiers_id": tiers_id,
                "libelle_ligne": mouvement.libelle
            })
            logger.info(f"✅ DEBIT: Crédit {compte_banque_numero} / Débit {compte_attente_debiteur}")

        return lignes

    except Exception as e:
        import traceback
        logger.error(f"❌ Erreur generate_ecritures_for_insert_by_mouvement: {e}")
        logger.error(f"   Traceback: {traceback.format_exc()}")
        raise  # Relever l'exception au lieu de la masquer


