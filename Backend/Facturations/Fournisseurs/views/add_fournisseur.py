from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.core.validators import validate_email as django_validate_email
from django.core.exceptions import ValidationError
from core.models.models_tables import Fournisseurs, Entreprises
from django.utils import timezone

from Facturations.Fournisseurs.services.validate_ice import validate_ice

class CreateFournisseurAPIView(APIView):

    def post(self, request):
        data = request.data
        # --- 1. Récupération entreprise_id ---
        entreprise_id = data.get("entreprise_id") or request.query_params.get("entreprise_id")
        if not entreprise_id:
            return Response(
                {"success": False, "error": "Entreprise non identifiée"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # --- 2. Vérification entreprise ---
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response({"success": False, "error": "Entreprise invalide"}, status=400)

        # --- 3. Validation des champs ---
        nom = data.get("nom")
        email = data.get("email")
        if not nom:
            return Response({"success": False, "error": "Le nom est obligatoire"}, status=400)
        if not email:
            return Response({"success": False, "error": "L'email est obligatoire"}, status=400)
        try:
            django_validate_email(email)
        except ValidationError:
            return Response({"success": False, "error": "Format d'email invalide"}, status=400)

        ice = data.get("ice")
        if ice and not validate_ice(ice):
            return Response({"success": False, "error": "Format ICE invalide (15 chiffres requis)"}, status=400)

        # --- 4. Vérifier doublon email ---
        if Fournisseurs.objects.filter(entreprise=entreprise, email=email).exists():
            return Response({"success": False, "error": "Un fournisseur avec cet email existe déjà"}, status=400)

        # --- 5. Création ORM ---
        try:
            fournisseur = Fournisseurs.objects.create(
                entreprise=entreprise,
                nom=nom,
                email=email,
                telephone=data.get("telephone"),
                adresse=data.get("adresse"),
                complement_adresse=data.get("complement_adresse"),
                ville=data.get("ville"),
                code_postal=data.get("code_postal"),
                pays=data.get("pays", "Maroc"),
                societe=data.get("societe"),
                rib=data.get("rib"),
                ice=ice,
                delai_livraison=data.get("delai_livraison", 0),
                note_qualite=data.get("note_qualite", 0),
                categorie=data.get("categorie", "Général"),
                statut=data.get("statut", "actif"),
                date_creation=timezone.now(),
            )

            fournisseur_data = {
                "id": fournisseur.id,
                "entreprise_id": entreprise.id,
                "nom": fournisseur.nom,
                "email": fournisseur.email,
                "telephone": fournisseur.telephone,
                "adresse": fournisseur.adresse,
                "complement_adresse": fournisseur.complement_adresse,
                "ville": fournisseur.ville,
                "code_postal": fournisseur.code_postal,
                "pays": fournisseur.pays,
                "societe": fournisseur.societe,
                "rib": fournisseur.rib,
                "ice": fournisseur.ice,
                "delai_livraison": fournisseur.delai_livraison,
                "note_qualite": float(fournisseur.note_qualite) if fournisseur.note_qualite else 0,
                "categorie": fournisseur.categorie,
                "statut": fournisseur.statut,
                "dateCreation": fournisseur.date_creation.strftime("%Y-%m-%d %H:%M:%S")
            }

            return Response(
                {"success": True, "message": "Fournisseur créé avec succès", "fournisseur": fournisseur_data},
                status=status.HTTP_201_CREATED
            )

        except Exception as e:
            print(f"Erreur lors de la création du fournisseur: {str(e)}")
            return Response(
                {"success": False, "error": "Erreur lors de la création du fournisseur"},
                status=500
            )
