"""
Endpoint de test pour valider le signal Devis → Mandat
URL: /api/test-devis-signal/
"""
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

@api_view(['POST'])
def test_devis_signal(request):
    """Tester le signal Devis → Mandat"""
    
    try:
        from decimal import Decimal
        from datetime import date
        from Entreprises.models import Entreprises
        from Entreprises.views_comptables import MandatComptable
        from core.models.models_tables import Devis
        
        # 1. Créer entreprise test
        test_e, _ = Entreprises.objects.get_or_create(
            nom="TEST_SIGNAL_API",
            defaults={"email": "test_api@test.com"}
        )
        
        # 2. Nettoyer - skip car problème de cascade
        # Devis.objects.filter(entreprise_0=test_e).delete()
        # MandatComptable.objects.filter(entreprise=test_e).delete()
        
        # 3. Créer un dévis unique avec timestamp
        import time
        unique_num = f"TEST_API_{int(time.time())}"
        devis = Devis.objects.create(
            numero=unique_num,
            entreprise_0=test_e,
            statut="Brouillon",
            montant_ht=Decimal("2000.00"),
            montant_ttc=Decimal("2400.00"),
            client_name="Test Client",
            date=date.today()
        )
        
        mandats_before = MandatComptable.objects.filter(entreprise=test_e).count()
        
        # 4. Changer statut
        devis.statut = "Validé"
        devis.save(update_fields=['statut'])
        
        # 5. Vérifier
        mandats_after = MandatComptable.objects.filter(entreprise=test_e).count()
        
        if mandats_after > mandats_before:
            mandat = MandatComptable.objects.filter(entreprise=test_e).latest('id')
            return Response({
                "success": True,
                "message": "✅ Signal fonctionne parfaitement!",
                "devis": {
                    "numero": devis.numero,
                    "statut": devis.statut,
                    "montant_ht": str(devis.montant_ht),
                    "montant_ttc": str(devis.montant_ttc)
                },
                "mandat": {
                    "id": mandat.id,
                    "statut": mandat.statut,
                    "entreprise_id": mandat.entreprise_id
                }
            }, status=status.HTTP_200_OK)
        else:
            return Response({
                "success": False,
                "message": "❌ Signal n'a pas créé de mandat",
                "details": {
                    "mandats_avant": mandats_before,
                    "mandats_apres": mandats_after
                }
            }, status=status.HTTP_400_BAD_REQUEST)
            
    except Exception as e:
        import traceback
        return Response({
            "success": False,
            "message": str(e),
            "error": type(e).__name__,
            "traceback": traceback.format_exc()
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
