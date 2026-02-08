from datetime import datetime
from django.db import transaction
from django.utils import timezone
from core.models.models_tables import ComptesBancaires, MouvementsBancaires, Releve, Entreprises
from Relives_bancaires.services import (
    generate_ecritures_for_insert_by_mouvement,
    get_provisional_ecriture_by_id,
    insert_ecriture_comptable,
    insert_lignes_ecritures
)

def convertir_date_fr_en(date_str):
    """Convertit une date JJ/MM/AAAA (ou variantes avec espaces/dashes/dots) en objet date Django.

    Accepts formats like: "08/07/2024", "2024-07-08", "08 07 2024", "08.07.2024", "08-07-2024".
    """
    if not date_str:
        return None

    s = date_str.replace("\xa0", " ").strip()

    # Normaliser les séparateurs (espaces, points, tirets -> slash)
    import re
    s_norm = re.sub(r"[\s\.-]+", '/', s)

    # Essayer le format DD/MM/YYYY
    try:
        return datetime.strptime(s_norm, "%d/%m/%Y").date()
    except ValueError:
        pass

    # Essayer le format YYYY-MM-DD (au cas où)
    try:
        return datetime.strptime(s_norm, "%Y/%m/%d").date()
    except ValueError:
        pass

    raise ValueError(f"Format de date invalide : {date_str} (normalisé: {s_norm})")

@transaction.atomic
def releves_insert(releve_data: dict, entreprise_id: int, releve_id: int = None):
    """
    Insère un mouvement bancaire dans Django ORM et génère les écritures comptables.

    Args:
        releve_data: dict avec les champs date_operation, libelle, montant, sens, banque, iban, source_import
        entreprise_id: ID de l'entreprise propriétaire du mouvement
        releve_id: ID du relevé parent (optionnel)
    Returns:
        int | None : ID du mouvement inséré, None si doublon
    """
    try:
        entreprise = Entreprises.objects.filter(id=entreprise_id).first()
        if not entreprise:
            raise ValueError(f"Entreprise {entreprise_id} non trouvée")

        # Récupération ou création du compte bancaire
        banque = releve_data.get("banque", "BanqueParDefaut")
        iban = releve_data.get("iban")

        # ✅ UTILISER L'IBAN COMME CLÉ UNIQUE (pas le nom_banque)
        compte, created = ComptesBancaires.objects.get_or_create(
            iban=iban,
            entreprise=entreprise,
            defaults={"nom_banque": banque}
        )
        
        # Mettre à jour le nom si changé
        if not created and compte.nom_banque != banque:
            compte.nom_banque = banque
            compte.save(update_fields=["nom_banque"])

        # Conversion de la date
        date_operation = convertir_date_fr_en(releve_data["date_operation"])

        # Vérification de doublon
        exists = MouvementsBancaires.objects.filter(
            compte_bancaire=compte,
            date_operation=date_operation,
            libelle=releve_data["libelle"],
            montant=releve_data["montant"],
            sens=releve_data["sens"],
            entreprise_id=entreprise_id
        ).exists()

        if exists:
            return None  # Mouvement déjà existant

        # Insertion du mouvement bancaire
        mouvement = MouvementsBancaires.objects.create(
            compte_bancaire=compte,
            date_operation=date_operation,
            libelle=releve_data["libelle"],
            montant=releve_data["montant"],
            sens=releve_data["sens"],
            statut_rapprochement="Valide",
            source_import=releve_data.get("source_import", "OCR"),
            entreprise_id=entreprise_id,
            releve_id=releve_id,
            created_at=timezone.now()
        )

        # Génération des écritures comptables associées
        ecriture_data = get_provisional_ecriture_by_id(mouvement.id)
        if isinstance(ecriture_data, dict) and ecriture_data.get("error"):
            print(f"❌ Erreur génération écriture : {ecriture_data['error']}")
            return mouvement.id  # ou raise, selon le besoin

        insert_ecriture_comptable(ecriture_data)
        print(f"✅ Écriture comptable insérée pour le mouvement ID: {mouvement.id}")
        print(f"affichage ecriture_data : {ecriture_data}")

        lignes_ecritures = generate_ecritures_for_insert_by_mouvement(mouvement.id)
        if not isinstance(lignes_ecritures, list) or not all(isinstance(l, dict) for l in lignes_ecritures):
            print("❌ Format lignes_ecritures invalide :", lignes_ecritures)
            return mouvement.id  # ou raise

        insert_lignes_ecritures(lignes_ecritures)
        print(f"affichage lignes ecritures : {lignes_ecritures}")

    except Exception as e:
        transaction.set_rollback(True)
        print(f"❌ Erreur insertion mouvement bancaire : {e}")
        raise
