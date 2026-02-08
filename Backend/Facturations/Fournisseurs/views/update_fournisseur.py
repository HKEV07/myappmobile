from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.core.validators import validate_email as django_validate_email
from django.core.exceptions import ValidationError
from django.utils import timezone
from core.models.models_tables import Fournisseurs, Entreprises

from Facturations.Fournisseurs.services.validate_ice import validate_ice
class UpdateFournisseurAPIView(APIView):

    def put(self, request, fournisseur_id):
        data = request.data
        entreprise_id = data.get("entreprise_id") or request.query_params.get("entreprise_id")

        if not entreprise_id:
            return Response({"success": False, "error": "Entreprise non identifiée"}, status=400)

        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response({"success": False, "error": "Entreprise invalide"}, status=400)

        # --- Validation email et ICE ---
        email = data.get("email")
        ice = data.get("ice")
        if email:
            try:
                django_validate_email(email)
            except ValidationError:
                return Response({"success": False, "error": "Format d'email invalide"}, status=400)
        if ice and not validate_ice(ice):
            return Response({"success": False, "error": "Format ICE invalide (15 chiffres requis)"}, status=400)

        try:
            fournisseur = Fournisseurs.objects.filter(id=fournisseur_id, entreprise=entreprise).first()
            if not fournisseur:
                return Response({"success": False, "error": "Fournisseur non trouvé"}, status=404)

            # --- Vérifier doublon email si modifié ---
            if email and Fournisseurs.objects.filter(entreprise=entreprise, email=email).exclude(id=fournisseur_id).exists():
                return Response({"success": False, "error": "Un fournisseur avec cet email existe déjà"}, status=400)

            # --- Mise à jour dynamique ---
            fields_mapping = [
                'nom', 'email', 'telephone', 'adresse', 'complement_adresse', 'ville',
                'code_postal', 'pays', 'societe', 'rib', 'ice', 'delai_livraison',
                'note_qualite', 'categorie', 'statut'
            ]
            for field in fields_mapping:
                if field in data:
                    setattr(fournisseur, field, data[field])

            fournisseur.date_modification = timezone.now()
            fournisseur.save()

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

            return Response({"success": True, "message": "Fournisseur mis à jour avec succès", "fournisseur": fournisseur_data}, status=200)

        except Exception as e:
            print(f"Erreur lors de la mise à jour du fournisseur: {str(e)}")
            return Response({"success": False, "error": "Erreur lors de la mise à jour du fournisseur"}, status=500)
