from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from django.core.exceptions import ValidationError

from Revision.Journaux.services.create_journal import create_journal
from core.models.models_tables import JournauxComptables, PlanComptable
from Entreprises.models import Entreprises
from ..serializers import JournalSerializer


@api_view(["POST"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def add_journal(request):
    try:
        entreprise_id = request.GET.get('entreprise_id')

        code = request.data.get("code")
        libelle = request.data.get("libelle")
        type_journal = request.data.get("type_journal", "GEN")
        compte_defaut_id = request.data.get("compte_defaut")

        # Validation
        if not code or not libelle:
            return Response(
                {"error": "Code et libellé sont requis"},
                status=400
            )

        code = code.upper()
        
        # Valider que les journaux BANQUE ont un compte 514xxx
        if type_journal == "BAN" and not compte_defaut_id:
            print("❌ Validation échouée: journal BANQUE sans compte_defaut_id")
            return Response(
                {
                    "error": "Un compte bancaire (514xxx) est obligatoire pour les journaux de type BANQUE"
                },
                status=400
            )
        
        # Si compte_defaut est fourni, le charger et valider
        compte_defaut = None
        if compte_defaut_id:
            try:
                entreprise = Entreprises.objects.get(id=entreprise_id)
                compte_defaut = PlanComptable.objects.get(
                    id_categorie=compte_defaut_id,
                    entreprise=entreprise
                )
                
                print(f"✅ Compte trouvé: {compte_defaut.compte_principal} - {compte_defaut.libelle_affiche}")
                
                # Valider le compte pour BANQUE
                if type_journal == "BAN":
                    if not (compte_defaut.compte_principal or "").startswith("514"):
                        return Response(
                            {
                                "error": f"Pour un journal BANQUE, le compte doit être 514xxx (reçu: {compte_defaut.compte_principal})"
                            },
                            status=400
                        )
            
            except PlanComptable.DoesNotExist:
                print(f"❌ Compte non trouvé: id_categorie={compte_defaut_id}")
                return Response(
                    {"error": "Compte par défaut non trouvé"},
                    status=404
                )
            except Entreprises.DoesNotExist:
                print(f"❌ Entreprise non trouvée: id={entreprise_id}")
                return Response(
                    {"error": "Entreprise non trouvée"},
                    status=404
                )
        
        # Créer le journal avec le compte_defaut (qui sera None pour les autres types)
        journal, error = create_journal(entreprise_id, code, libelle, type_journal, compte_defaut)

        if error:
            return Response({"error": error}, status=400)

        serializer = JournalSerializer(journal)

        return Response(
            {
                "message": "Journal ajouté avec succès",
                **serializer.data
            },
            status=201
        )

    except Exception as e:
        print("❌ Erreur POST journal:", e)
        import traceback
        traceback.print_exc()
        
        # Formatter l'erreur correctement
        error_msg = str(e)
        if isinstance(e, Exception) and hasattr(e, 'messages'):
            error_msg = e.messages[0] if e.messages else str(e)
        
        return Response({"error": error_msg}, status=500)
