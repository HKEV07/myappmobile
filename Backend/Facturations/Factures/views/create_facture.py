# views/factures/create_facture.py
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework import status
import traceback

from core.models.models_tables import (
    FacturationFacture, GsStock, GsReservationsStock
)
from Utilisateurs.models import Users
from Entreprises.models import Entreprises
from django.db import transaction
from django.utils import timezone

from Facturations.Factures.tasks import generate_facture_pdf_task
from Ventes.services.insert_vente import ventes_insert
from Achats.services.categorie import get_categorie_id_by_libelle

from celery_config import app as celery_app

@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def create_facture(request):
    data = request.data
    print("📥 Requête création facture reçue:", data)
    
    try:
        # --------------------------- 1. Required fields ---------------------------
        required_fields = ['numero', 'client_name', 'date', 'montant_ht', 'montant_ttc', 'entreprise_id']
        for field in required_fields:
            if not data.get(field):
                return Response({
                    "success": False,
                    "error": f"Le champ '{field}' est obligatoire"
                }, status=400)
        
        # --------------------------- 2. Retrieve user + entreprise ---------------------------
        user_id = data.get("created_by")
        if not user_id:
            return Response({"success": False, "error": "created_by est obligatoire"}, status=400)
        
        user = Users.objects.get(id=user_id)
        entreprise_id = int(data["entreprise_id"])
        entreprise = Entreprises.objects.get(id=entreprise_id)
        
        # --------------------------- 3. Facture number duplication ---------------------------
        if FacturationFacture.objects.filter(numero=data["numero"], entreprise_0_id=entreprise_id).exists():
            return Response({
                "success": False,
                "error": "Ce numéro de facture existe déjà."
            }, status=400)
        
        # --------------------------- 4. Stock Validation & Instance Storage ---------------------------
        items = data.get("items", [])
        items_with_stock = [i for i in items if i.get("id_stock")]
        
        # ✅ Dictionnaire pour stocker les instances GsStock
        stock_instances = {}
        
        for item in items_with_stock:
            id_stock = int(item["id_stock"])
            quantity = float(item.get("quantity", 0))
            
            try:
                stock = GsStock.objects.get(id_stock=id_stock, id_entreprise=entreprise_id)
                stock_instances[id_stock] = stock  # ✅ Stocker l'instance
            except GsStock.DoesNotExist:
                return Response({
                    "success": False,
                    "error": f"Produit '{item.get('designation')}' introuvable dans le stock."
                }, status=404)
            
            disponible = (stock.stock_actuel or 0) - (stock.stock_reserve or 0)
            if disponible < quantity:
                return Response({
                    "success": False,
                    "error": f"Stock insuffisant pour {stock.nom} ({stock.ref}). Disponible={disponible}, Demandé={quantity}"
                }, status=400)
        
        # --------------------------- 5. Create facture & reservations ---------------------------
        with transaction.atomic():
            facture = FacturationFacture.objects.create(
                numero=data["numero"],
                client_name=data["client_name"],
                client_address=data.get("client_address", ""),
                client_complement=data.get("client_complement", ""),
                client_postalcode=data.get("client_postalcode", ""),
                client_city=data.get("client_city", ""),
                client_country=data.get("client_country", "Maroc"),
                client_ice=data.get("client_ice", ""),
                client_telephone=data.get("client_telephone", ""),
                date=data["date"],
                intitule=data.get("intitule", ""),
                type=data.get("type", "Facture"),
                reglement=data.get("reglement", "30 jours"),
                remise=data.get("remise", 0),
                sous_total_ht=data.get("sous_total_ht", 0),
                remise_global=data.get("remise_global", 0),
                montant_ht=data["montant_ht"],
                montant_ttc=data["montant_ttc"],
                statut=data.get("statut", "En attente"),
                items=items,
                entreprise=data.get("entreprise", {}),
                entreprise_0_id=entreprise_id,
                logo=data.get("logo"),
                created_by=user,
                # Template customization
                template_id=data.get("template_id"),
                theme=data.get("theme"),
                primary_color=data.get("primary_color"),
                show_tva=data.get("show_tva", True),
                show_intitule=data.get("show_intitule", True),
                show_due_date=data.get("show_due_date", True),
                show_echance=data.get("show_echance", True),
            )
            
            # ---------- Stock Reservations ----------
            reservations_info = []
            for item in items_with_stock:
                id_stock = int(item["id_stock"])
                quantity = float(item["quantity"])
                stock = stock_instances[id_stock]  # ✅ Récupérer l'instance stockée
                
                reservation = GsReservationsStock.objects.create(
                    id_stock=stock,  # ✅ Passer l'INSTANCE, pas l'ID
                    id_facture=facture.id,
                    quantite_reservee=quantity,
                    statut_reservation="reserve",
                    id_entreprise=entreprise_id,
                    created_by=user.id  # ✅ Passer l'ID, pas l'instance User
                )
                
                stock.stock_reserve = (stock.stock_reserve or 0) + quantity
                stock.save()
                
                reservations_info.append({
                    "id_reservation": reservation.id_reservation,
                    "id_stock": stock.id_stock,
                    "produit_nom": stock.nom,
                    "produit_ref": stock.ref,
                    "quantite_reservee": quantity
                })
        
        # --------------------------- 6. Insert vente ---------------------------
        categorie_id = get_categorie_id_by_libelle("", entreprise_id)
        ventes_insert({
            "date": timezone.now().strftime("%Y-%m-%d"),
            "id_doc": None,  # Sera mis à jour après génération PDF
            "taille": "0 KB",  # Sera mis à jour après génération PDF
            "date_facture": data["date"],
            "client": data["client_name"],
            "numero_facture": data["numero"],
            "categorie_id": categorie_id,
            "ht": data["montant_ht"],
            "tva": data["montant_ttc"] - data["montant_ht"],
            "ttc": data["montant_ttc"],
        }, entreprise_id)
        
        # --------------------------- 7. Lancer la génération PDF asynchrone ---------------------------
        task = celery_app.send_task(
            'Facturations.Factures.tasks.generate_facture_pdf_task',
            kwargs={
                'facture_id': facture.id,
                'user_id': user.id,
                'entreprise_id': entreprise_id
            }
        )
        
        print(f"✅ Facture créée, génération PDF lancée (task_id: {task.id})")
        
        return Response({
            "success": True,
            "message": "Facture créée avec succès, PDF en cours de génération",
            "facture_id": facture.id,
            "task_id": task.id,
            "reservations": reservations_info,
            "pdf_status": "generating"
        }, status=201)
        
    except Exception as e:
        traceback.print_exc()
        return Response({"success": False, "error": str(e)}, status=500)
