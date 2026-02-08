from core.models.models_tables import Factures, PlanComptable
from Achats.services.journal_utils import get_id_journal_by_libelle, get_id_journal_by_libelle_vente

def prepare_data_for_ecritures_comptable_inserte(facture_id: int, entreprise_id: int):
    """
    Prépare les données pour insérer une écriture comptable à partir d'une facture.
    Utilise uniquement Django ORM.
    """
    try:
        # 🔹 Récupérer la facture
        facture = Factures.objects.filter(id=facture_id).first()
        if not facture:
            print(f"⚠️ Facture {facture_id} non trouvée.")
            return None

        # 🔹 Récupérer le libellé du plan comptable
        libelle_pc = ""
        if facture.categorie_id:
            libelle_pc = (
                PlanComptable.objects
                .filter(id_categorie=facture.categorie_id)
                .values_list("libelle_affiche", flat=True)
                .first()
            ) or ""

        # 🔹 Logique libellé selon type facture
        facture_type = (facture.type or "").lower()
        if "achat" in facture_type:
            libelle = f"Achat {libelle_pc}"
        elif "vente" in facture_type:
            libelle = f"Vente {libelle_pc}"
        else:
            libelle = libelle_pc

        # 🔹 Détermination du journal
        # journal_id = get_id_journal_by_libelle(facture.type)

        if "vente" in facture_type:
            journal_id = get_id_journal_by_libelle_vente(facture.type,entreprise_id)
        else:
            # Utilise le libellé du type de facture pour chercher le journal
            journal_id = get_id_journal_by_libelle(facture.type,entreprise_id)
            if not journal_id:
                journal_id = facture.id_journal if hasattr(facture, 'id_journal') else 1
        print(f"📝 Préparation écriture pour facture {facture_id} avec libellé '{libelle}' et journal ID {journal_id}")
        result = {
            "facture_id": facture.id,
            "exercice_id": facture.exercice_id,
            "date_ecriture": facture.date_facture,
            "statut": "en_attente",
            "mouvement_id": None,
            "libelle": libelle,
            "journal_id": journal_id,
        }

        print(f"✅ Facture {facture_id} récupérée avec succès : {result}")
        return result

    except Exception as e:
        print(f"❌ Erreur lors de la préparation des données pour facture {facture_id} : {e}")
        return None
