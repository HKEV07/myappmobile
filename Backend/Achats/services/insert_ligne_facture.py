from core.models.models_tables import LignesFactures, Factures
from django.db import transaction

def insert_ligne_facture(id_facture, facture_infos):
    """
    Insère ou met à jour une ligne de facture via ORM selon id_facture + description.
    """

    ht = facture_infos.get("montant_ht", 0.0)
    ttc = facture_infos.get("montant_ttc", 0.0)
    taux_tva_str = facture_infos.get("taux_tva", "0 %")
    taux_tva = float(taux_tva_str.replace("%", "")) if taux_tva_str else 0.0
    montant_tva = round(ht * taux_tva / 100, 2)
    description = facture_infos.get("description")
    compte = facture_infos.get("compte")

    if not description:
        print("⚠️ Aucune description fournie, insertion annulée.")
        return False

    try:
        # Récupérer l'instance Factures
        facture_instance = Factures.objects.get(id=id_facture)

        with transaction.atomic():
            ligne, created = LignesFactures.objects.update_or_create(
                id_facture=facture_instance,  # <- passer l'instance, pas l'ID
                description=description,
                defaults={
                    "montant_ht": ht,
                    "taux_tva": taux_tva,
                    "montant_tva": montant_tva,
                    "montant_ttc": ttc,
                    "compte": compte
                }
            )

        if created:
            print(f"✅ Ligne facture insérée pour id_facture={id_facture} (id_ligne={ligne.id_ligne})")
        else:
            print(f"🔄 Ligne facture mise à jour (id_ligne={ligne.id_ligne})")

        return True

    except Factures.DoesNotExist:
        print(f"❌ Facture id={id_facture} introuvable.")
        return False

    except Exception as e:
        print(f"❌ Erreur ORM upsert ligne facture : {e}")
        return False
