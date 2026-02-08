from rest_framework import serializers

class UpdateDevisStatutSerializer(serializers.Serializer):
    statut = serializers.CharField()
