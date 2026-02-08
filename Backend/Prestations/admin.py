from django.contrib import admin
from core.models.models_tables import DemandePrestation


@admin.register(DemandePrestation)
class DemandePrestatationAdmin(admin.ModelAdmin):
    list_display = ('id', 'entreprise', 'statut', 'montant_ttc', 'date_demande', 'date_modification')
    list_filter = ('statut', 'date_demande', 'entreprise')
    search_fields = ('notes', 'entreprise__nom')
    readonly_fields = ('date_demande', 'date_modification', 'id')
    
    fieldsets = (
        ('Informations', {
            'fields': ('id', 'entreprise', 'date_demande', 'date_modification')
        }),
        ('Contenu', {
            'fields': ('prestations', 'notes')
        }),
        ('Montants', {
            'fields': ('montant_total', 'montant_tva', 'montant_ttc')
        }),
        ('Statut', {
            'fields': ('statut',)
        }),
    )
    
    fieldsets = (
        ('Informations générales', {
            'fields': ('entreprise', 'statut', 'notes')
        }),
        ('Prestations', {
            'fields': ('prestations',)
        }),
        ('Montants', {
            'fields': ('montant_total', 'montant_tva', 'montant_ttc')
        }),
        ('Dates', {
            'fields': ('date_demande', 'date_modification')
        }),
    )
