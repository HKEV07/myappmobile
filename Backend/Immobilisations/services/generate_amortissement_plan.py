from datetime import datetime
from dateutil.relativedelta import relativedelta
from django.db import transaction
from core.models.models_tables import AmortissementsPrevisionnels

def generate_amortissement_plan(immobilisation_id, valeur_origine, duree, date_mise_en_service, exercice_id, methode):
    """
    Génère un plan d'amortissement (linéaire ou dégressif) 
    et insère les lignes dans la table amortissements_previsionnels.
    """
    try:
        date_service = datetime.strptime(date_mise_en_service, "%Y-%m-%d")
        cumul = 0
        valeur_nette = valeur_origine

        with transaction.atomic():  # sécurité: rollback si une insertion échoue
            # Cas Linéaire / Mensuel
            if methode.lower() in ["linéaire", "lineaire", "mensuel"]:
                montant_mensuel = round(valeur_origine / duree, 2)

                for i in range(duree):
                    date_echeance = (date_service + relativedelta(months=i+1)).replace(day=28)
                    cumul += montant_mensuel
                    valeur_nette = round(valeur_origine - cumul, 2)

                    AmortissementsPrevisionnels.objects.create(
                        immobilisation_id=immobilisation_id,
                        date_echeance=date_echeance,
                        montant=montant_mensuel,
                        cumule=cumul,
                        valeur_nette=max(valeur_nette, 0),
                        exercice_id=exercice_id,
                        statut="Prévu"
                    )

            # Cas Dégressif
            elif methode.lower() in ["dégressif", "degressif"]:
                coefficient = 1.75
                taux_lineaire = 1 / (duree / 12)
                taux_degressif = taux_lineaire * coefficient

                for i in range(duree):
                    date_echeance = (date_service + relativedelta(months=i+1)).replace(day=28)
                    montant_mensuel = round(valeur_nette * taux_degressif, 2)
                    cumul += montant_mensuel
                    valeur_nette = round(valeur_nette - montant_mensuel, 2)

                    AmortissementsPrevisionnels.objects.create(
                        immobilisation_id=immobilisation_id,
                        date_echeance=date_echeance,
                        montant=montant_mensuel,
                        cumule=cumul,
                        valeur_nette=max(valeur_nette, 0),
                        exercice_id=exercice_id,
                        statut="Prévu"
                    )

        print(f"✅ Plan d'amortissement généré pour l'immobilisation {immobilisation_id}.")
        return True

    except Exception as e:
        print(f"❌ Erreur lors de la génération du plan d'amortissement : {e}")
        return False
