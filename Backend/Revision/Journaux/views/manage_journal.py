"""
Endpoint pour modifier ou supprimer un journal comptable
"""
from rest_framework.decorators import api_view, permission_classes, authentication_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from django.views.decorators.csrf import csrf_protect
from django.core.exceptions import ValidationError

from core.models.models_tables import JournauxComptables, PlanComptable
from Entreprises.models import Entreprises
from Revision.Journaux.serializers import JournalSerializer


@api_view(["GET", "PUT", "DELETE"])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
@csrf_protect
def manage_journal(request, journal_id):
    """
    GET: Récupérer un journal
    PUT: Modifier un journal
    DELETE: Supprimer un journal
    """
    try:
        entreprise_id = request.GET.get('entreprise_id')
        
        if not entreprise_id:
            return Response(
                {"error": "Paramètre 'entreprise_id' requis"},
                status=400
            )
        
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
        except Entreprises.DoesNotExist:
            return Response(
                {"error": "Entreprise non trouvée"},
                status=404
            )
        
        try:
            journal = JournauxComptables.objects.get(
                id_journal=journal_id,
                entreprise=entreprise
            )
        except JournauxComptables.DoesNotExist:
            return Response(
                {"error": "Journal non trouvé"},
                status=404
            )
        
        # GET: Récupérer
        if request.method == "GET":
            serializer = JournalSerializer(journal)
            return Response(serializer.data, status=200)
        
        # PUT: Modifier
        elif request.method == "PUT":
            code = request.data.get("code", journal.code)
            libelle = request.data.get("libelle", journal.libelle)
            type_journal = request.data.get("type_journal", journal.type_journal)
            compte_defaut_id = request.data.get("compte_defaut")
            
            if not code or not libelle:
                return Response(
                    {"error": "Code et libellé sont requis"},
                    status=400
                )
            
            # Vérifier le compte par défaut si fourni
            compte_defaut = None
            if compte_defaut_id:
                try:
                    compte_defaut = PlanComptable.objects.get(
                        id_categorie=compte_defaut_id,
                        entreprise=entreprise
                    )
                except PlanComptable.DoesNotExist:
                    return Response(
                        {"error": "Compte par défaut non trouvé"},
                        status=404
                    )
                
                # Valider que le compte est 514xxx pour journaux BANQUE
                if type_journal == "BAN":
                    if not (compte_defaut.compte_principal or "").startswith("514"):
                        return Response(
                            {
                                "error": f"❌ Pour un journal BANQUE, le compte doit être 514xxx (reçu: {compte_defaut.compte_principal})"
                            },
                            status=400
                        )
            
            # Vérifier validation pour BANQUE
            if type_journal == "BAN" and not compte_defaut_id:
                return Response(
                    {
                        "error": "❌ Un compte bancaire (514xxx) est obligatoire pour les journaux de type BANQUE"
                    },
                    status=400
                )
            
            # Mettre à jour
            journal.code = code.upper()
            journal.libelle = libelle
            journal.type_journal = type_journal
            journal.compte_defaut = compte_defaut
            
            try:
                journal.clean()
                journal.save()
            except ValidationError as e:
                return Response(
                    {"error": str(e)},
                    status=400
                )
            
            serializer = JournalSerializer(journal)
            return Response(
                {
                    "message": "Journal modifié avec succès",
                    **serializer.data
                },
                status=200
            )
        
        # DELETE: Supprimer
        elif request.method == "DELETE":
            journal_code = journal.code
            journal_libelle = journal.libelle
            journal.delete()
            
            return Response(
                {
                    "message": f"Journal '{journal_libelle}' ({journal_code}) supprimé avec succès"
                },
                status=200
            )
    
    except Exception as e:
        print(f"❌ Erreur manage_journal: {e}")
        return Response(
            {"error": str(e)},
            status=500
        )
