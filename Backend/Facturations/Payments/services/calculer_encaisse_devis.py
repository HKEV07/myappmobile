from django.utils import timezone
from decimal import Decimal
from core.models.models_tables import Devis, PaiementsEffectues
from django.db.models import Sum


def calculer_encaisse_devis(devis_id):
    """
    Calcule le total encaissé pour un devis et met à jour la colonne encaisse
    en utilisant les modèles Django.
    """
    try:
        # Récupérer le devis
        devis = Devis.objects.get(id=devis_id)
        
        # Calculer le total des paiements effectués pour ce devis
        total_encaisse = PaiementsEffectues.objects.filter(devis=devis).aggregate(
            total=Sum('montant')
        )['total'] or Decimal('0.00')
        
        # Mettre à jour le devis
        devis.encaisse = total_encaisse
        devis.date_modification = timezone.now()
        devis.save(update_fields=['encaisse', 'date_modification'])
        
        print(f"✅ Encaisse du devis {devis_id} calculée et mise à jour: {total_encaisse} MAD")
        return total_encaisse

    except Devis.DoesNotExist:
        print(f"❌ Le devis avec l'ID {devis_id} n'existe pas.")
        return Decimal('0.00')
    except Exception as e:
        print(f"❌ Erreur lors du calcul de l'encaisse: {e}")
        return Decimal('0.00')
