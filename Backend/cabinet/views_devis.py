"""
Endpoints pour que le Cabinet comptable voie les devis reçus des clients
"""
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.permissions import IsAuthenticated
from core.models.models_tables import Devis
from cabinet.models import Cabinet

@api_view(['GET'])
@authentication_classes([SessionAuthentication])
@permission_classes([IsAuthenticated])
def get_devis_for_cabinet(request):
    """
    Récupère les devis reçus par un cabinet
    Requête: GET /api/cabinet/devis-recus/
    Retourne: Liste des devis en attente de validation (Brouillon)
    """
    try:
        # Récupérer le cabinet de l'utilisateur depuis la session Django
        from Utilisateurs.models import Users
        
        # Chercher l'utilisateur dans la table Users
        # Si on a un utilisateur authentifié Django, il doit avoir un email
        user_email = request.user.email if hasattr(request.user, 'email') else request.user.username
        
        user = Users.objects.filter(email=user_email).first()
        
        if not user or not user.cabinet_id:
            # Debug: afficher ce qu'on a trouvé
            print(f"❌ get_devis_for_cabinet: User non trouvé")
            print(f"   user_email: {user_email}")
            print(f"   request.user: {request.user}")
            print(f"   Utilisateur trouvé: {user}")
            if user:
                print(f"   cabinet_id: {user.cabinet_id}")
            
            return Response({
                "error": "Cabinet non trouvé pour cet utilisateur",
                "devis_recus": []
            }, status=status.HTTP_200_OK)
        
        cabinet = Cabinet.objects.get(id=user.cabinet_id)
        
        print(f"✅ get_devis_for_cabinet: Cabinet trouvé")
        print(f"   User: {user.email}")
        print(f"   Cabinet ID: {cabinet.id}")
        print(f"   Cabinet nom: {cabinet.nom}")
        
        # Récupérer tous les devis où le cabinet_info.nom correspond au nom du cabinet
        # Ces devis ont été créés quand le client a demandé un devis à ce cabinet
        all_devis = Devis.objects.exclude(
            statut__in=['Approuvé']  # Exclure les devis déjà traités
        ).order_by('-date_creation')
        
        devis_data = []
        for devis in all_devis:
            # Vérifier si le cabinet_info.nom du devis correspond au nom du cabinet courant
            if devis.items and isinstance(devis.items, dict):
                cabinet_info = devis.items.get('cabinet_info', {})
                cabinet_nom_in_devis = cabinet_info.get('nom', '').strip()
                if cabinet_nom_in_devis == cabinet.nom.strip():
                    print(f"✅ Devis trouvé: {devis.numero} pour {cabinet.nom}")
                    devis_data.append({
                        "id": devis.id,
                        "numero": devis.numero,
                        "statut": devis.statut,
                        "date_creation": devis.date_creation.isoformat() if devis.date_creation else devis.date.isoformat(),
                        "entreprise": {
                            "id": devis.entreprise_0.id if devis.entreprise_0 else None,
                            "nom": devis.entreprise_0.nom if devis.entreprise_0 else None,
                            "email": devis.entreprise_0.email if devis.entreprise_0 else None,
                        },
                        "client_phone": devis.client_telephone,
                        "cabinet_info": cabinet_info,
                    })
        
        print(f"📊 Total devis trouvés: {len(devis_data)}")
        
        return Response({
            "success": True,
            "cabinet": {
                "id": cabinet.id,
                "nom": cabinet.nom,
            },
            "devis_recus": devis_data,
            "total": len(devis_data)
        }, status=status.HTTP_200_OK)
        
    except Cabinet.DoesNotExist:
        return Response({
            "error": "Cabinet non trouvé",
            "devis_recus": []
        }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        import traceback
        return Response({
            "error": str(e),
            "traceback": traceback.format_exc()[:200]
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
def soumettre_reponse_devis(request, devis_id):
    """
    Le cabinet soumet sa réponse au devis (prestation + tarif)
    Requête: PUT /api/cabinet/devis/{devis_id}/soumettre/
    Charge: {
        "prestation_proposee": "Description des services",
        "tarif_propose": 5000,
        "duree_mission": "3 mois",
        "details_supplementaires": "Autres détails"
    }
    
    Cela met à jour le devis avec statut "Réponse en attente"
    """
    try:
        devis = Devis.objects.get(id=devis_id)
        
        data = request.data
        prestation = data.get('prestation_proposee', '')
        tarif = data.get('tarif_propose', 0)
        duree = data.get('duree_mission', '')
        details = data.get('details_supplementaires', '')
        
        if not prestation or not tarif:
            return Response({
                "error": "Prestation et tarif sont requis"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Stocker la réponse du cabinet dans le champ items (JSON)
        if not devis.items:
            devis.items = {}
        
        devis.items['cabinet_reponse'] = {
            'prestation_proposee': prestation,
            'tarif_propose': float(tarif),
            'duree_mission': duree,
            'details_supplementaires': details,
            'date_reponse': str(__import__('datetime').datetime.now().isoformat())
        }
        
        # Changer le statut à "Réponse en attente" (en attente de réponse du client)
        devis.statut = "Réponse en attente"
        devis.montant_ttc = tarif
        devis.montant_ht = tarif / 1.2 if tarif > 0 else 0  # Approximation HTsans TVA
        devis.save()
        
        print(f"\n{'='*60}")
        print(f"✅ CABINET A SOUMIS UNE RÉPONSE")
        print(f"   Devis: {devis.numero}")
        print(f"   Prestation: {prestation}")
        print(f"   Tarif: {tarif} MAD")
        print(f"   → Client peut maintenant accepter ou refuser")
        print(f"{'='*60}\n")
        
        return Response({
            "success": True,
            "message": "Réponse soumise avec succès",
            "devis": {
                "id": devis.id,
                "numero": devis.numero,
                "statut": devis.statut,
                "reponse": devis.items.get('cabinet_reponse') if devis.items else None
            }
        }, status=status.HTTP_200_OK)
        
    except Devis.DoesNotExist:
        return Response({
            "error": "Devis non trouvé",
        }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        return Response({
            "error": str(e),
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
def accepter_devis(request, devis_id):
    """
    Le client accepte la réponse du cabinet
    Requête: PUT /api/devis/{devis_id}/accepter/
    
    Cela déclenche le signal qui créera automatiquement un MandatComptable
    """
    try:
        devis = Devis.objects.get(id=devis_id)
        
        if devis.statut != "Réponse en attente":
            return Response({
                "error": f"Devis doit être en attente de réponse (actuel: {devis.statut})"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Changer le statut du devis à "Accepté"
        ancien_statut = devis.statut
        devis.statut = "Accepté"
        devis.save(update_fields=['statut'])
        
        print(f"\n{'='*60}")
        print(f"✅ CLIENT A ACCEPTÉ LE DEVIS")
        print(f"   Devis: {devis.numero}")
        print(f"   Ancien statut: {ancien_statut}")
        print(f"   Nouveau statut: {devis.statut}")
        print(f"   → Signal va créer le MandatComptable automatiquement")
        print(f"{'='*60}\n")
        
        return Response({
            "success": True,
            "message": "Devis accepté. Un mandat a été créé automatiquement.",
            "devis": {
                "id": devis.id,
                "numero": devis.numero,
                "statut": devis.statut,
            }
        }, status=status.HTTP_200_OK)
        
    except Devis.DoesNotExist:
        return Response({
            "error": "Devis non trouvé",
        }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        return Response({
            "error": str(e),
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
def refuser_devis(request, devis_id):
    """
    Le client refuse la réponse du cabinet
    Requête: PUT /api/devis/{devis_id}/refuser/
    """
    try:
        devis = Devis.objects.get(id=devis_id)
        
        if devis.statut != "Réponse en attente":
            return Response({
                "error": f"Devis doit être en attente de réponse (actuel: {devis.statut})"
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Changer le statut du devis à "Refusé"
        devis.statut = "Refusé"
        devis.save(update_fields=['statut'])
        
        print(f"\n{'='*60}")
        print(f"❌ CLIENT A REFUSÉ LE DEVIS")
        print(f"   Devis: {devis.numero}")
        print(f"   Nouveau statut: Refusé")
        print(f"{'='*60}\n")
        
        return Response({
            "success": True,
            "message": "Devis refusé.",
            "devis": {
                "id": devis.id,
                "numero": devis.numero,
                "statut": devis.statut,
            }
        }, status=status.HTTP_200_OK)
        
    except Devis.DoesNotExist:
        return Response({
            "error": "Devis non trouvé",
        }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        return Response({
            "error": str(e),
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
def valider_devis(request, devis_id):
    """
    Le cabinet valide un devis reçu (OLD - Deprecated)
    Requête: PUT /api/cabinet/devis/{devis_id}/valider/
    Charge: {"statut": "Validé"}
    
    Cela déclenche le signal qui créera automatiquement un MandatComptable
    """
    try:
        devis = Devis.objects.get(id=devis_id)
        
        # Changer le statut du devis à "Validé"
        ancien_statut = devis.statut
        devis.statut = "Validé"
        devis.save(update_fields=['statut'])
        
        print(f"\n{'='*60}")
        print(f"✅ CABINET A VALIDÉ LE DEVIS")
        print(f"   Devis: {devis.numero}")
        print(f"   Ancien statut: {ancien_statut}")
        print(f"   Nouveau statut: {devis.statut}")
        print(f"   → Signal va créer le MandatComptable automatiquement")
        print(f"{'='*60}\n")
        
        return Response({
            "success": True,
            "message": "Devis validé. Un mandat a été créé automatiquement.",
            "devis": {
                "id": devis.id,
                "numero": devis.numero,
                "statut": devis.statut,
            }
        }, status=status.HTTP_200_OK)
        
    except Devis.DoesNotExist:
        return Response({
            "error": "Devis non trouvé",
        }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        return Response({
            "error": str(e),
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
