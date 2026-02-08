import logging
from django.db import connection, transaction

def insert_plan_comptable_service(outputplan):
    """
    Insert multiple plan_comptable records into the database using raw SQL.
    """
    try:
        with connection.cursor() as cursor:
            insert_query = """
                INSERT INTO plan_comptable (libelle_affiche, compte_principal, affichage_interface, classe, entreprise_id)
                VALUES (%s, %s, %s, %s, %s)
            """
            values = [
                (
                    item.get('intitule'),
                    item.get('numero'),
                    1,  # affichage_interface (default true)
                    "None",  # classe par défaut
                    item.get('entreprise_id'),
                )
                for item in outputplan
            ]

            cursor.executemany(insert_query, values)
        logging.info(f"{len(values)} comptes insérés dans plan_comptable.")
        return len(values)

    except Exception as e:
        logging.error(f"Erreur lors de l'insertion du plan comptable : {str(e)}")
        raise e


def save_plan_comptable_service(comptes, entreprise_id):
    """
    Sauvegarde les comptes du plan comptable (insertion ou mise à jour) pour une entreprise donnée.
    """
    comptes_ajoutes = 0
    comptes_ignores = 0
    erreurs = []

    try:
        with transaction.atomic():  # Rollback automatique en cas d'erreur
            with connection.cursor() as cursor:
                for compte in comptes:
                    try:
                        # Vérification des champs requis
                        numero = str(compte.get('numero', '')).strip()
                        intitule = str(compte.get('intitule', '')).strip()

                        if not numero or not intitule:
                            erreurs.append(f"Compte {numero}: champs manquants ou vides")
                            comptes_ignores += 1
                            continue

                        # Vérifie si le compte existe déjà
                        check_query = """
                            SELECT COUNT(*) FROM plan_comptable
                            WHERE compte_principal = %s AND entreprise_id = %s
                        """
                        cursor.execute(check_query, [numero, entreprise_id])
                        exists = cursor.fetchone()[0] > 0

                        if exists:
                            # Mise à jour éventuelle
                            update_query = """
                                UPDATE plan_comptable
                                SET libelle_affiche = %s
                                WHERE compte_principal = %s AND entreprise_id = %s
                            """
                            cursor.execute(update_query, [intitule, numero, entreprise_id])
                            comptes_ignores += 1
                        else:
                            # Nouveau compte → insertion
                            compte['entreprise_id'] = entreprise_id
                            insert_plan_comptable_service([compte])
                            comptes_ajoutes += 1

                    except Exception as e:
                        erreurs.append(f"Erreur pour compte {compte.get('numero', '')}: {str(e)}")
                        comptes_ignores += 1
                        logging.error(f"Erreur lors du traitement du compte {compte.get('numero', '')}: {str(e)}")
                        continue

        return {
            "ajoutes": comptes_ajoutes,
            "ignores": comptes_ignores,
            "erreurs": erreurs,
        }

    except Exception as e:
        logging.error(f"Erreur transactionnelle dans save_plan_comptable_service: {str(e)}")
        raise e
