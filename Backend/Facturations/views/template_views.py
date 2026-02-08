from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.core.exceptions import ValidationError
from Facturations.models.devis_facture_template import DevisFactureTemplate
from Entreprises.models import Entreprises


class ListCreateTemplatesView(APIView):
    """
    GET: Récupère tous les templates pour une entreprise
    POST: Crée un nouveau template
    """
    
    def get(self, request, entreprise_id):
        """Récupère les templates d'une entreprise"""
        try:
            templates = DevisFactureTemplate.objects.filter(
                entreprise_id=entreprise_id
            ).values()
            
            return Response({
                "success": True,
                "templates": list(templates),
                "count": templates.count()
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def post(self, request, entreprise_id):
        """Crée un nouveau template"""
        try:
            entreprise = Entreprises.objects.get(id=entreprise_id)
            
            data = request.data
            
            # Vérifier que les champs requis sont présents
            if not data.get('nom'):
                return Response({
                    "success": False,
                    "error": "Le nom du template est requis"
                }, status=status.HTTP_400_BAD_REQUEST)
            
            template = DevisFactureTemplate.objects.create(
                entreprise=entreprise,
                nom=data.get('nom'),
                type=data.get('type', 'both'),
                is_default=data.get('is_default', False),
                intitule_template=data.get('intitule_template', 'Devis'),
                conditions_paiement=data.get('conditions_paiement', '30 jours'),
                notes_standard=data.get('notes_standard', ''),
                theme=data.get('theme', 'standard'),
                primary_color=data.get('primary_color', '#3b82f6'),
                logo_url=data.get('logo_url', ''),
                show_tva=data.get('show_tva', True),
                show_discount=data.get('show_discount', True),
                show_notes=data.get('show_notes', True),
                show_qr_code=data.get('show_qr_code', False),
                default_items=data.get('default_items', []),
                created_by=request.user.id if request.user.is_authenticated else None
            )
            
            return Response({
                "success": True,
                "message": f"Template '{template.nom}' créé avec succès",
                "template": template.get_as_dict()
            }, status=status.HTTP_201_CREATED)
        
        except Entreprises.DoesNotExist:
            return Response({
                "success": False,
                "error": "Entreprise non trouvée"
            }, status=status.HTTP_404_NOT_FOUND)
        
        except ValidationError as e:
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
        
        except Exception as e:
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class TemplateDetailView(APIView):
    """
    GET: Récupère un template spécifique
    PUT: Met à jour un template
    DELETE: Supprime un template
    """
    
    def get(self, request, template_id):
        """Récupère un template par son ID"""
        try:
            template = DevisFactureTemplate.objects.get(id=template_id)
            
            return Response({
                "success": True,
                "template": template.get_as_dict()
            }, status=status.HTTP_200_OK)
        
        except DevisFactureTemplate.DoesNotExist:
            return Response({
                "success": False,
                "error": "Template non trouvé"
            }, status=status.HTTP_404_NOT_FOUND)
    
    def put(self, request, template_id):
        """Met à jour un template"""
        try:
            template = DevisFactureTemplate.objects.get(id=template_id)
            data = request.data
            
            # Mettre à jour les champs
            if 'nom' in data:
                template.nom = data['nom']
            if 'type' in data:
                template.type = data['type']
            if 'is_default' in data:
                template.is_default = data['is_default']
            if 'intitule_template' in data:
                template.intitule_template = data['intitule_template']
            if 'conditions_paiement' in data:
                template.conditions_paiement = data['conditions_paiement']
            if 'notes_standard' in data:
                template.notes_standard = data['notes_standard']
            if 'theme' in data:
                template.theme = data['theme']
            if 'primary_color' in data:
                template.primary_color = data['primary_color']
            if 'logo_url' in data:
                template.logo_url = data['logo_url']
            if 'show_tva' in data:
                template.show_tva = data['show_tva']
            if 'show_discount' in data:
                template.show_discount = data['show_discount']
            if 'show_notes' in data:
                template.show_notes = data['show_notes']
            if 'show_qr_code' in data:
                template.show_qr_code = data['show_qr_code']
            if 'default_items' in data:
                template.default_items = data['default_items']
            
            template.save()
            
            return Response({
                "success": True,
                "message": "Template mis à jour avec succès",
                "template": template.get_as_dict()
            }, status=status.HTTP_200_OK)
        
        except DevisFactureTemplate.DoesNotExist:
            return Response({
                "success": False,
                "error": "Template non trouvé"
            }, status=status.HTTP_404_NOT_FOUND)
        
        except ValidationError as e:
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    def delete(self, request, template_id):
        """Supprime un template"""
        try:
            template = DevisFactureTemplate.objects.get(id=template_id)
            template_name = template.nom
            template.delete()
            
            return Response({
                "success": True,
                "message": f"Template '{template_name}' supprimé avec succès"
            }, status=status.HTTP_200_OK)
        
        except DevisFactureTemplate.DoesNotExist:
            return Response({
                "success": False,
                "error": "Template non trouvé"
            }, status=status.HTTP_404_NOT_FOUND)


class GetDefaultTemplateView(APIView):
    """Récupère le template par défaut pour une entreprise"""
    
    def get(self, request, entreprise_id):
        """Récupère le template par défaut"""
        try:
            template = DevisFactureTemplate.objects.filter(
                entreprise_id=entreprise_id,
                is_default=True
            ).first()
            
            if not template:
                # Si aucun par défaut, retourner le plus récent
                template = DevisFactureTemplate.objects.filter(
                    entreprise_id=entreprise_id
                ).order_by('-updated_at').first()
            
            if not template:
                return Response({
                    "success": True,
                    "template": None,
                    "message": "Aucun template trouvé pour cette entreprise"
                }, status=status.HTTP_200_OK)
            
            return Response({
                "success": True,
                "template": template.get_as_dict()
            }, status=status.HTTP_200_OK)
        
        except Exception as e:
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
