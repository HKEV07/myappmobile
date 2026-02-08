from core.models.models_tables import EcrituresComptables, JournauxComptables
from django.db import transaction

def insert_ecriture_comptable(facture_info):
    """
    Insère une écriture comptable à partir des informations d'une facture via l'ORM Django.

    Args:
        facture_info (dict): contient les clés suivantes :
            - exercice_id
            - journal_id
            - date_ecriture
            - libelle
            - status   <-- Notez le champ correct
            - facture_id
            - mouvement_id
            - reference (optionnelle)
    Returns:
        EcrituresComptables | None : l’objet créé ou None en cas d’échec.
    """

    if not facture_info:
        print("❌ facture_info est vide, insertion annulée.")
        return None

    journal_id = facture_info.get("journal_id")
    print(f"🔍 Vérification de l'existence du journal id={journal_id}...")
    if not JournauxComptables.objects.filter(id_journal=journal_id).exists():
        print(f"❌ Journal id={journal_id} n'existe pas, insertion annulée.")
        return None

    try:
        with transaction.atomic():
            ecriture = EcrituresComptables.objects.create(
                exercice_id = facture_info.get("exercice_id"),
                journal_id = facture_info.get("journal_id"),
                date_ecriture = facture_info.get("date_ecriture"),
                libelle = facture_info.get("libelle"),
                status = facture_info.get("statut") or "en_attente",  # mappez `statut` à `status`
                facture_id = facture_info.get("facture_id"),
                mouvement_id = facture_info.get("mouvement_id"),
                reference = facture_info.get("reference")
            )

        print(f"✅ Écriture comptable créée (id={ecriture.id}) pour la facture {facture_info.get('facture_id')}.")
        return ecriture

    except Exception as e:
        print(f"❌ Erreur ORM lors de la création de l'écriture comptable : {e}")
        return None
