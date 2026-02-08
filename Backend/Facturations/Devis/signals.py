"""
Signal pour créer automatiquement un MandatComptable quand un devis est validé
"""

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db import transaction
from datetime import datetime

from core.models.models_tables import Devis
from Entreprises.views_comptables import MandatComptable
from Entreprises.models import Entreprises
from cabinet.models import Cabinet


@receiver(post_save, sender=Devis)
def create_mandate_on_devis_validation(sender, instance, created, update_fields, **kwargs):
    """
    Signal: Quand un devis change de statut → "Validé" ou "Approuvé" ou "Accepté"
    → Créer automatiquement un MandatComptable
    → Attacher le cabinet à l'entreprise
    """
    
    # Ignorer les créations de devis (on attend une mise à jour du statut)
    if created:
        return
    
    # Ignorer si le statut n'a pas changé
    if update_fields and 'statut' not in update_fields:
        return
    
    # Statuts qui déclenchent la création de mandat
    # - "Validé": Cabinet valide le devis sans proposer de modification
    # - "Accepté": Client accepte la réponse du cabinet (prestation + tarif)
    VALIDATION_STATUTS = ['validé', 'approuvé', 'accepté', 'validated', 'approved', 'accepted']
    
    if not instance.statut or instance.statut.lower() not in VALIDATION_STATUTS:
        return
    
    print(f"\n{'='*70}")
    print(f"📋 SIGNAL: Devis #{instance.numero} validé")
    print(f"   Statut: {instance.statut}")
    # Correction : accès à l'ID de l'entreprise via la clé étrangère entreprise_0_id
    print(f"   Entreprise ID: {instance.entreprise_0_id}")
    print(f"{'='*70}")
    
    try:
        with transaction.atomic():
            # 1️⃣ Récupérer l'entreprise
            try:
                # Correction : accès à l'objet Entreprises via la clé étrangère entreprise_0
                entreprise = instance.entreprise_0
                if not entreprise:
                    print(f"❌ Entreprise non trouvée (clé étrangère nulle)")
                    return
            except Exception as e:
                print(f"❌ Erreur lors de la récupération de l'entreprise: {e}")
                return
            print(f"✅ Entreprise trouvée: {entreprise.nom}")
            
            # 2️⃣ Vérifier s'il y a déjà un mandat accepté
            mandat_accepte = MandatComptable.objects.filter(
                entreprise=entreprise,
                statut='accepte'
            ).first()
            
            if mandat_accepte:
                print(f"⚠️ Un mandat est déjà accepté: {mandat_accepte.comptable_nom}")
                print(f"   Impossible de créer un nouveau mandat")
                return
            
            # 3️⃣ Déterminer le cabinet requis
            cabinet = None
            cabinet_name = "Inconnu"
            
            # Chercher le cabinet en utilisant client_name du devis
            if instance.client_name:
                cabinet = Cabinet.objects.filter(
                    nom__icontains=instance.client_name[:30]
                ).first()
                if cabinet:
                    cabinet_name = cabinet.nom
                    print(f"✅ Cabinet trouvé: {cabinet.nom}")
            
            print(f"✅ Création du MandatComptable...")
            
            # À adapter selon comment le cabinet est stocké dans le devis
            mandat = MandatComptable.objects.create(
                entreprise=entreprise,
                comptable_nom=instance.client_name or f"Cabinet (devis #{instance.numero})",
                comptable_google_id=f"devis_{instance.id}",
                comptable_adresse=instance.client_address or "",
                comptable_telephone=instance.client_telephone or "",
                comptable_email=instance.client_email or "",
                statut='en_attente',
                date_creation=datetime.now()
            )
            
            print(f"✅ MandatComptable créé:")
            print(f"   - ID: {mandat.id}")
            print(f"   - Entreprise: {entreprise.nom}")
            print(f"   - Comptable: {mandat.comptable_nom}")
            print(f"   - Statut: {mandat.statut}")
            print(f"   - Date: {mandat.date_creation}")
            
            # 4️⃣ Attacher le cabinet à l'entreprise
            if cabinet:
                ancien_cabinet = entreprise.cabinet.nom if entreprise.cabinet else "Aucun"
                entreprise.cabinet = cabinet
                entreprise.save(update_fields=['cabinet_id'])
                print(f"\n🔗 Entreprise attachée au cabinet:")
                print(f"   - Entreprise: {entreprise.nom}")
                print(f"   - Cabinet avant: {ancien_cabinet}")
                print(f"   - Cabinet après: {cabinet.nom}")
            else:
                print(f"\n⚠️ Aucun cabinet trouvé, entreprise non attachée")
            
    except Exception as e:
        print(f"❌ Erreur lors de la création du mandat: {e}")
        import traceback
        traceback.print_exc()
