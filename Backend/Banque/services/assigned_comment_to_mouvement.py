from core.models.models_tables import MouvementsBancaires, EcrituresComptables, LignesEcritures, PlanComptable
from Utilisateurs.models import UtilisateursEntreprises
from Achats.services.categorie import get_categorie_id_by_libelle
import logging

logger = logging.getLogger(__name__)

def assigned_comment_to_mouvement(entreprise_id, stat_m, note, categorie, date_operation, montant, libelle):
    """
    Met à jour les informations d'un mouvement bancaire (version ORM).
    """

    # 1) Récupération entreprise
    # ue = UtilisateursEntreprises.objects.filter(user__email=email).first()
    # if not ue:
    #     raise ValueError(f"Aucune entreprise associée à l'utilisateur {email}")

    # entreprise_id = ue.entreprise_id

    # 2) Localisation du mouvement bancaire
    mouvement = MouvementsBancaires.objects.filter(
        date_operation=date_operation,
        montant=montant,
        libelle=libelle,
        compte_bancaire__entreprise_id=entreprise_id
    ).first()

    if not mouvement:
        raise ValueError(
            f"❌ Mouvement bancaire introuvable : {libelle} | {montant} | {date_operation}"
        )

    # 3) Mise à jour
    mouvement.statut_rapprochement = stat_m
    mouvement.categorie = categorie
    mouvement.ccommentaire = note
    mouvement.save(update_fields=["statut_rapprochement", "categorie", "ccommentaire"])

    print(f"✅ Commentaire ajouté au mouvement {mouvement.id}")
    
    # ✅ NOUVEAU: Mettre à jour les écritures comptables associées
    # Quand on change la catégorie, on doit remplacer le compte d'attente par le compte de la catégorie
    if categorie:
        try:
            ecriture = EcrituresComptables.objects.filter(mouvement_id=mouvement.id).first()
            if ecriture:
                # Récupérer l'ID de la catégorie à partir de son libellé
                # Essayer d'abord exactement, puis insensible à la casse si pas trouvé
                categorie_id = get_categorie_id_by_libelle(categorie, entreprise_id)
                compte_definif = None
                
                if not categorie_id:
                    # Chercher insensible à la casse via get_categories_by_entreprise
                    from Categorisation.services.get_categories_by_entreprise import get_categories_by_entreprise
                    all_cats = list(get_categories_by_entreprise(entreprise_id))
                    for cat in all_cats:
                        if cat['nom_categorie'].lower() == categorie.lower():
                            # Récupérer directement le compte_principal du dictionnaire
                            compte_definif = cat.get('id_categorie__compte_principal')
                            break
                else:
                    # Si on a trouvé categorie_id, chercher le compte_principal
                    plan_cat = PlanComptable.objects.filter(
                        id_categorie=categorie_id
                    ).first()
                    if plan_cat:
                        compte_definif = plan_cat.compte_principal
                
                if not compte_definif:
                    logger.warning(f"⚠️ Pas de compte_principal pour la catégorie '{categorie}'")
                else:
                    # Trouver les lignes d'écriture avec le compte d'attente
                    lignes = LignesEcritures.objects.filter(id_ecriture=ecriture.id)
                    
                    for ligne in lignes:
                        # ✅ Remplacer UNIQUEMENT les comptes d'attente (449700 ou 349700)
                        compte_str = str(ligne.compte_comptable)
                        if compte_str in ['449700', '349700']:
                            old_compte = ligne.compte_comptable
                            ligne.compte_comptable = compte_definif
                            ligne.save(update_fields=['compte_comptable'])
                            logger.info(
                                f"✅ Ligne écriture mise à jour lors du changement de catégorie: "
                                f"{old_compte} → {compte_definif} "
                                f"(mouvement={mouvement.id}, catégorie={categorie})"
                            )
                            print(f"✅ Écriture mise à jour: {old_compte} → {compte_definif}")
        except Exception as e:
            logger.warning(f"⚠️ Erreur lors de la mise à jour des écritures: {e}")
            # Continuer même si la mise à jour échoue

    return mouvement.id
