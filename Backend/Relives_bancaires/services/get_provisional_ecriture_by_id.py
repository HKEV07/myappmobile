from core.models.models_tables import MouvementsBancaires, PaiementsFactures, Bank, JournauxComptables
import logging

logger = logging.getLogger(__name__)


def get_provisional_ecriture_by_id(mouvement_id):
    """
    Récupère un mouvement bancaire par ID et prépare les informations
    pour une écriture provisoire, avec recherche de paiement associé.
    
    ✅ Le journal_id est récupéré depuis la configuration de l'entreprise
    """

    try:
        # ✅ Récupérer le mouvement bancaire avec ses relations
        mouvement = (
            MouvementsBancaires.objects
            .select_related('compte_bancaire')
            .only("id", "date_operation", "libelle", "compte_bancaire__iban", "compte_bancaire__entreprise_id")
            .filter(id=mouvement_id)
            .first()
        )

        if not mouvement:
            return {"error": f"Aucun mouvement trouvé avec id {mouvement_id}"}

        # ✅ Récupérer le journal BAN de l'entreprise du compte bancaire
        journal_id = None
        entreprise_id = mouvement.compte_bancaire.entreprise_id if mouvement.compte_bancaire else None
        
        if entreprise_id:
            # Chercher le journal BAN pour cette entreprise
            journal_ban = JournauxComptables.objects.filter(
                code='BAN',
                entreprise_id=entreprise_id
            ).first()
            if journal_ban:
                journal_id = journal_ban.id_journal
                logger.info(f"✅ Journal BAN trouvé pour entreprise {entreprise_id}: ID={journal_id}")
            else:
                logger.warning(f"⚠️ Aucun journal BAN trouvé pour entreprise {entreprise_id}")
                # Fallback: chercher le journal BAN par défaut sans filtre entreprise
                journal_ban = JournauxComptables.objects.filter(code='BAN').first()
                if journal_ban:
                    journal_id = journal_ban.id_journal
                    logger.warning(f"   → Utilise journal BAN par défaut: ID={journal_id}")
        
        if not journal_id:
            logger.error(f"❌ Impossible de trouver un journal BAN valide pour mouvement {mouvement_id}")
            return {"error": f"Aucun journal BAN disponible pour ce mouvement"}
        
        logger.info(f"📊 get_provisional_ecriture_by_id - journal_id utilisé: {journal_id}")


        # ✅ Vérifier s’il existe un paiement lié à ce mouvement
        paiement = (
            PaiementsFactures.objects
            .only("facture_id")
            .filter(mouvement_bancaire_id=mouvement_id)
            .first()
        )
        facture_id = paiement.facture_id if paiement else None

        # ✅ Préparer les données de l’écriture provisoire
        result = {
            "exercice_id": None,  # Peut être rempli ailleurs selon ta logique
            "date_ecriture": mouvement.date_operation,
            "journal_id": journal_id,
            "libelle": f"Mouvement provisoire {mouvement.libelle}",
            "status": "provisoire",
            "facture_id": facture_id,
            "mouvement_id": mouvement.id,
            "reference": None,
        }

        return result

    except Exception as e:
        return {"error": str(e)}
