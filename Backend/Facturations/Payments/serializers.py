from rest_framework import serializers


class PaiementPlanifieFactureSerializer(serializers.Serializer):
    facture_numero = serializers.CharField()
    mode = serializers.CharField()
    montant = serializers.DecimalField(max_digits=10, decimal_places=2)
    date = serializers.DateField()
    justificatif = serializers.CharField(required=False, allow_blank=True)
    notes = serializers.CharField(required=False, allow_blank=True)
    cheques = serializers.JSONField(required=False)
