from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from Dashboard.services.dashboard_service import DashboardService
from rest_framework.authentication import SessionAuthentication
from django.views.decorators.csrf import csrf_protect
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from Banque.services.get_sold_init import get_last_solde_initial

# @api_view(['GET'])
# @permission_classes([IsAuthenticated])

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_ventes_dashboard(request):
    """
    Récupère toutes les données du bloc Ventes
    """
    try:
        entreprise_id = request.GET.get("entreprise_id") 

        print("l'id de l'entreprise est pour ventes", entreprise_id) 

        # KPIs Ventes
        kpis = DashboardService.get_ventes_kpis(entreprise_id)
        
        # CA par produit
        ca_produits = DashboardService.get_ca_par_produit(entreprise_id)

        print("les donnees de backent de ventes retourne est:",kpis, ca_produits)
        
        return Response({
            'success': True,
            'data': {
                'kpis': kpis,
                'ca_par_produit': ca_produits
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# @api_view(['GET'])
# @permission_classes([IsAuthenticated])

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_achats_dashboard(request):
    """
    Récupère toutes les données du bloc Achats
    """
    try:
        entreprise_id = request.GET.get("entreprise_id")

        print("l'id de l'entreprise est pour achates", entreprise_id) 

        # KPIs Achats
        kpis = DashboardService.get_achats_kpis(entreprise_id)
        
        # Dépenses par catégorie
        depenses = DashboardService.get_depenses_par_categorie(entreprise_id)
        print("les donnees de l'achat dans backent retourne pour est", kpis, depenses )
        return Response({
            'success': True,
            'data': {
                'kpis': kpis,
                'depenses_par_categorie': depenses
            }
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# @api_view(['GET'])
# @permission_classes([IsAuthenticated])

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_flux_tresorerie(request):
    """
    Récupère les flux de trésorerie
    Query params: period = '7days' | '30days' | 'historic'
    """
    try:
        entreprise_id = request.GET.get("entreprise_id")
        period = request.GET.get('period', 'historic')
        
        flux = DashboardService.get_flux_tresorerie(entreprise_id, period)
        
        return Response({
            'success': True,
            'data': flux
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET', 'POST'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def get_solde_initial(request):
    """
    GET: Récupère le solde initial de l'entreprise
    POST: Initialise/crée un solde initial pour l'entreprise
    
    POST params: {
        "entreprise_id": int,
        "solde_montant": float,
        "date_init": "YYYY-MM-DD" (optionnel, par défaut aujourd'hui)
    }
    """
    try:
        if request.method == 'GET':
            # GET: Récupérer le solde initial existant
            entreprise_id = request.GET.get("entreprise_id")
            print(f"📊 Dashboard.get_solde_initial (GET) appelée")
            print(f"   entreprise_id reçu: {entreprise_id} (type: {type(entreprise_id).__name__})")
            
            if not entreprise_id:
                print(f"⚠️ entreprise_id manquant!")
                return Response({
                    'success': False,
                    'error': 'entreprise_id is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            solde_init = get_last_solde_initial(entreprise_id)
            print(f"   get_last_solde_initial({entreprise_id}) retourne: {solde_init}")
            
            solde_value = float(solde_init) if solde_init is not None else 0
            print(f"   ✅ solde_value finale: {solde_value}")
            
            return Response({
                'success': True,
                'data': {
                    'sold_init': solde_value
                }
            }, status=status.HTTP_200_OK)
        
        else:  # POST
            # POST: Initialiser un solde initial
            from core.models.models_tables import ComptesBancaires, Releve
            from datetime import datetime
            import json
            
            print(f"📊 Dashboard.get_solde_initial (POST) appelée")
            
            # Parser le body JSON
            try:
                data = json.loads(request.body)
            except:
                data = request.POST
            
            entreprise_id = data.get("entreprise_id")
            solde_montant = data.get("solde_montant", 0)
            date_init = data.get("date_init")
            
            print(f"   Paramètres reçus:")
            print(f"   - entreprise_id: {entreprise_id}")
            print(f"   - solde_montant: {solde_montant}")
            print(f"   - date_init: {date_init}")
            
            if not entreprise_id:
                return Response({
                    'success': False,
                    'error': 'entreprise_id is required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            # Parser la date
            if date_init:
                try:
                    date_init = datetime.strptime(date_init, "%Y-%m-%d").date()
                except:
                    date_init = None
            
            if not date_init:
                from django.utils import timezone
                date_init = timezone.now().date()
            
            # Récupérer ou créer un compte bancaire pour cette entreprise
            compte = ComptesBancaires.objects.filter(entreprise_id=entreprise_id).first()
            
            if not compte:
                print(f"⚠️ Aucun compte bancaire trouvé pour l'entreprise {entreprise_id}")
                return Response({
                    'success': False,
                    'error': f'Aucun compte bancaire trouvé pour l\'entreprise {entreprise_id}'
                }, status=status.HTTP_404_NOT_FOUND)
            
            # Créer un relevé avec le solde initial
            releve = Releve.objects.create(
                compte_bancaire=compte,
                date_init=date_init,
                solde_init=float(solde_montant),
                date_fin=date_init,
                solde_final=float(solde_montant)
            )
            
            print(f"✅ Relevé bancaire créé avec solde_init={solde_montant}")
            print(f"   Détails: releve_id={releve.id}, compte_id={compte.id}, date_init={date_init}")
            
            return Response({
                'success': True,
                'message': f'Solde initial initialisé à {solde_montant} MAD',
                'data': {
                    'releve_id': releve.id,
                    'sold_init': float(solde_montant),
                    'date_init': str(date_init),
                    'compte_id': compte.id
                }
            }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        print(f"❌ Exception dans get_solde_initial: {e}")
        import traceback
        traceback.print_exc()
        return Response({
            'success': False,
            'error': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)