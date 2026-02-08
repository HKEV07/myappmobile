"""
Serializers pour les prestations du Cabinet et Entreprise
"""
from rest_framework import serializers
from .models_prestations import PrestationCabinet, PrestationEntreprise


class PrestationCabinetSerializer(serializers.ModelSerializer):
    """Serializer pour les prestations du cabinet"""
    
    class Meta:
        model = PrestationCabinet
        fields = [
            'id',
            'cabinet',
            'nom',
            'description',
            'prix',
            'duree',
            'inclus',
            'icon',
            'actif',
            'ordre',
            'date_creation',
            'date_modification'
        ]
        read_only_fields = ['id', 'cabinet', 'date_creation', 'date_modification']


class PrestationEntrepriseSerializer(serializers.ModelSerializer):
    """Serializer pour les prestations spécifiques à l'entreprise"""
    prestation_cabinet_nom = serializers.CharField(
        source='prestation_cabinet.nom',
        read_only=True
    )
    
    class Meta:
        model = PrestationEntreprise
        fields = [
            'id',
            'entreprise',
            'prestation_cabinet',
            'prestation_cabinet_nom',
            'nom',
            'description',
            'prix',
            'duree',
            'inclus',
            'icon',
            'actif',
            'est_custom',
            'date_creation',
            'date_modification'
        ]
        read_only_fields = ['id', 'date_creation', 'date_modification']


class PrestationsMixteSerializer(serializers.Serializer):
    """
    Serializer pour retourner les prestations mixtes :
    - Prestations du cabinet (lecture seule)
    - Prestations custom de l'entreprise
    """
    prestations_cabinet = PrestationCabinetSerializer(many=True, read_only=True)
    prestations_custom = PrestationEntrepriseSerializer(many=True, read_only=True)
