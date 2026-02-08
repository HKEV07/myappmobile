from core.models.models_tables import FacturationFacture, PaiementsEffectuesFacture
from datetime import datetime

cnt = 0
for f in FacturationFacture.objects.filter(statut='Payée'):
    exists = PaiementsEffectuesFacture.objects.filter(facture_numero=f.numero, entreprise_id=f.entreprise_0_id).exists()
    if not exists:
        montant = float(getattr(f, 'montant_ttc', 0) or 0)
        PaiementsEffectuesFacture.objects.create(
            facture_numero=f.numero,
            mode_paiement='Indéfini',
            montant=montant,
            numero_paiement=f'AUTO-BACKFILL-{f.id}-{int(datetime.now().timestamp())}',
            justificatif='Paiement backfill automatique',
            notes='Backfill: facture déjà marquée payée mais sans enregistrement de paiement',
            date_effectue=datetime.now().date(),
            statut='effectue',
            date_creation=datetime.now(),
            entreprise_id=f.entreprise_0_id
        )
        cnt += 1

print('Paiements backfilled:', cnt)
