from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.utils import timezone
from django.db import transaction
import json
from datetime import datetime
from io import BytesIO

from core.models.models_tables import (
    Devis, FacturationFacture, Entreprises
)
from Utilisateurs.models import Users


from Facturations.Devis.services.creer_mouvements_stock_facture import creer_mouvements_stock_facture
from utils.azure_storage import storage_file
from Ventes.services.insert_vente import ventes_insert
from Achats.services.categorie import get_categorie_id_by_libelle

from Facturations.Devis.services.pdf_generator_service import generate_Facture_pdf


class GenererFactureDepuisDevisAPIView(APIView):

    def post(self, request, devis_id):
        data = request.data

        # -----------------------------
        # 1) Validation user
        # -----------------------------
        user_id = data.get("created_by")
        user_email = data.get("user_email")
        user_denomination = data.get("user_denomination")
        
        if not user_id:
            return Response(
                {"success": False, "error": "Informations utilisateur manquantes"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # ⭐ CORRECTION: Récupérer l'instance Users AVANT de l'utiliser
        try:
            user = Users.objects.get(id=user_id)
        except Users.DoesNotExist:
            return Response(
                {"success": False, "error": f"Utilisateur avec l'ID {user_id} non trouvé"},
                status=status.HTTP_404_NOT_FOUND
            )

        # -----------------------------
        # 2) Vérifier devis
        # -----------------------------
        devis = Devis.objects.filter(id=devis_id).select_related("entreprise_0").first()
        
        if not devis:
            return Response(
                {"success": False, "error": "Devis non trouvé"},
                status=status.HTTP_404_NOT_FOUND
            )

        entreprise = devis.entreprise_0
        entreprise_id = entreprise.id
                

        # -----------------------------
        # 3) Convert items JSON
        # -----------------------------
        items = devis.items
        if isinstance(items, str):
            items_json = items
            items_list = json.loads(items)
        else:
            items_json = json.dumps(items or [])
            items_list = items or []

        # -----------------------------
        # 4) Génération numéro facture
        # -----------------------------
        now = timezone.now()
        prefix = f"FT-{now.year}{now.month:02d}-"
        
        last_facture = FacturationFacture.objects.filter(
            numero__startswith=prefix,
            entreprise_0_id=entreprise_id
        ).order_by("-date_creation", "-id").first()

        if last_facture:
            suffix = last_facture.numero.replace(prefix, "")
            num = int("".join(filter(str.isdigit, suffix))) + 1
        else:
            # ⭐ CORRECTION: Utiliser entreprise_0_id au lieu de entreprise_id
            count = FacturationFacture.objects.filter(
                numero__startswith=prefix,
                entreprise_0_id=entreprise_id
            ).count()
            num = count + 1

        numero_facture = f"{prefix}{num:03d}"

        # -----------------------------
        # 5) CRÉATION FACTURE ORM
        # -----------------------------
        try:
            with transaction.atomic():

                facture = FacturationFacture.objects.create(
                    numero=numero_facture,
                    client_name=devis.client_name,
                    client_address=devis.client_address,
                    client_complement=devis.client_complement,
                    client_postalcode=devis.client_postalcode,
                    client_city=devis.client_city,
                    client_country=devis.client_country,
                    client_ice=devis.client_ice,
                    client_telephone=devis.client_telephone,
                    date=now.date(),
                    intitule=devis.intitule,
                    type="Facture",
                    reglement=devis.reglement,
                    remise=devis.remise,
                    sous_total_ht=devis.sous_total_ht,
                    remise_global=devis.remise_global,
                    montant_ht=devis.montant_ht,
                    montant_ttc=devis.montant_ttc,
                    statut="Payée",
                    items=items_json,
                    entreprise=json.dumps({
                        "nom": entreprise.nom or "",
                        "adresse": entreprise.adresse or "",
                        "telephone": entreprise.telephone or "",
                        "email": entreprise.email or "",
                        "rib": entreprise.rib or "",
                        "ice": entreprise.ice or "",
                        "rc": entreprise.rc or "",
                        "tp": entreprise.tp or "",
                        "code_swift": entreprise.code_swift or "",
                        "id_fiscale": entreprise.id_fiscale or "",
                        "workspace": entreprise.workspace or "",
                    }),
                    entreprise_0=entreprise,  # ⭐ CORRECTION: Utiliser entreprise_0 (instance) au lieu de entreprise_id
                    logo=devis.logo,
                    devis=devis,
                    devis_numero=devis.numero,
                    created_by=user,
                    date_creation=now,
                    date_modification=now
                )

                # ------------------------------------------
                # 6) Mouvement stock = IMPORTANT
                # ------------------------------------------
                succes_mouvements = creer_mouvements_stock_facture(
                    devis.id,
                    entreprise_id,
                    user_id
                )

                # ------------------------------------------
                # 7) Génération PDF → Azure
                # ------------------------------------------
                facture_pdf_data = {
                    "numero": facture.numero,
                    "date": facture.date.strftime("%Y-%m-%d"),
                    "intitule": facture.intitule,
                    "type": facture.type,
                    "reglement": facture.reglement,
                    "remise": facture.remise,
                    "sous_total_ht": facture.sous_total_ht,
                    "remise_global": facture.remise_global,
                    "montant_ht": facture.montant_ht,
                    "montant_ttc": facture.montant_ttc,
                    "logo": facture.logo,
                    "theme": "standard",
                    "primaryColor": "#3b82f6",
                    "showTVA": True,
                    "currency": "MAD",
                    "client": {
                        "name": facture.client_name,
                        "address": facture.client_address,
                        "complement": facture.client_complement,
                        "postalCode": facture.client_postalcode,
                        "city": facture.client_city,
                        "country": facture.client_country,
                        "ice": facture.client_ice,
                        "telephone": facture.client_telephone,
                    },
                    "items": items_list,
                    "entreprise": json.loads(facture.entreprise),
                }

                pdf_bytes = generate_Facture_pdf(facture_pdf_data)

                pdf_file = BytesIO(pdf_bytes)
                pdf_file.name = f"Facture_{numero_facture}.pdf"  # Déjà présent

                # CORRECTION ICI :
                id_doc = storage_file(
                    f"Facture_{numero_facture}.pdf",  # Nom du fichier
                    pdf_file,                         # Objet fichier
                    "ventes",                         # Type d'opération
                    user_denomination,                # Nom d'utilisateur
                    user_id                           # ID utilisateur
                )

                # ------------------------------------------
                # 8) Insertion dans ventes
                # ------------------------------------------
                categorie_id = get_categorie_id_by_libelle("", entreprise_id)

                ventes_insert(
                    {
                        "date": now.strftime("%Y-%m-%d"),
                        "id_doc": id_doc,
                        "taille": f"{len(pdf_bytes) / 1024:.1f} KB",
                        "date_facture": now.date().strftime("%Y-%m-%d"),
                        "client": facture.client_name,
                        "numero_facture": facture.numero,
                        "categorie_vente": "",
                        "type": "vente",
                        "devise": "MAD",
                        "ht": facture.montant_ht,
                        "tva": facture.montant_ttc - facture.montant_ht,
                        "ttc": facture.montant_ttc,
                        "categorie_id": categorie_id,
                        "id_journal": 2,
                        "is_existing": 1
                    },
                    entreprise_id,
                    # user_email
                )

                # ------------------------------------------
                # 9) Mise à jour du devis
                # ------------------------------------------
                devis.statut = "Facturé"
                devis.date_modification = now
                devis.save()

        except Exception as e:
            return Response(
                {"success": False, "error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

        # ------------------------------------------
        # RESPONSE OK
        # ------------------------------------------
        return Response({
            "success": True,
            "message": "Facture générée avec succès",
            "facture_id": facture.id,
            "numero_facture": facture.numero,
            "devis_numero": devis.numero,
            "entreprise_id": entreprise_id,
            "statut": "Payée",
            "id_doc": id_doc,
            "mouvements_stock_crees": succes_mouvements
        }, status=status.HTTP_201_CREATED)
