from django.db import models
from django.core.exceptions import ValidationError
from Entreprises.models import Entreprises
import json


class DevisFactureTemplate(models.Model):
    """
    Template pour les devis et factures.
    Permet de pré-remplir les informations et d'appliquer un style cohérent.
    """
    
    TEMPLATE_TYPE_CHOICES = [
        ('devis', 'Devis'),
        ('facture', 'Facture'),
        ('both', 'Devis et Facture'),
    ]
    
    # Informations de base
    entreprise = models.ForeignKey(Entreprises, on_delete=models.CASCADE, related_name='devis_templates')
    nom = models.CharField(max_length=255, help_text="Nom du template (ex: 'Standard 2025')")
    type = models.CharField(max_length=10, choices=TEMPLATE_TYPE_CHOICES, default='both')
    is_default = models.BooleanField(default=False, help_text="Utiliser ce template par défaut")
    
    # Contenu du template
    intitule_template = models.CharField(
        max_length=255, 
        blank=True, 
        default="Devis",
        help_text="Intitulé par défaut pour les nouveaux devis"
    )
    conditions_paiement = models.CharField(
        max_length=100, 
        blank=True, 
        default="30 jours",
        help_text="Conditions de paiement par défaut"
    )
    notes_standard = models.TextField(
        blank=True,
        help_text="Notes qui apparaîtront automatiquement sur les devis/factures"
    )
    
    # Style et présentation
    theme = models.CharField(
        max_length=50,
        default="standard",
        help_text="Thème de présentation (standard, moderne, minimal, etc.)"
    )
    primary_color = models.CharField(
        max_length=7,
        default="#3b82f6",
        help_text="Couleur primaire (format hex)"
    )
    logo_url = models.URLField(blank=True, help_text="URL du logo de l'entreprise")
    
    # Éléments de document
    show_tva = models.BooleanField(default=True)
    show_discount = models.BooleanField(default=True)
    show_notes = models.BooleanField(default=True)
    show_qr_code = models.BooleanField(default=False)
    
    # Items par défaut (JSON)
    default_items = models.JSONField(
        default=list,
        blank=True,
        help_text="Items par défaut à inclure dans chaque nouveau devis"
    )
    
    # Métadonnées
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.IntegerField(null=True, blank=True)
    
    class Meta:
        db_table = 'devis_facture_templates'
        verbose_name = "Template Devis/Facture"
        verbose_name_plural = "Templates Devis/Factures"
        ordering = ['-is_default', '-updated_at']
        unique_together = ('entreprise', 'nom')
    
    def __str__(self):
        return f"{self.nom} ({self.get_type_display()}) - {self.entreprise.nom}"
    
    def clean(self):
        # Vérifier qu'une seule template par défaut
        if self.is_default:
            existing_default = DevisFactureTemplate.objects.filter(
                entreprise=self.entreprise,
                is_default=True
            ).exclude(id=self.id).first()
            
            if existing_default:
                raise ValidationError(
                    f"Un template par défaut existe déjà: {existing_default.nom}"
                )
    
    def save(self, *args, **kwargs):
        self.clean()
        super().save(*args, **kwargs)
    
    def get_as_dict(self):
        """Retourne le template sous forme de dictionnaire"""
        return {
            'id': self.id,
            'nom': self.nom,
            'type': self.type,
            'is_default': self.is_default,
            'intitule_template': self.intitule_template,
            'conditions_paiement': self.conditions_paiement,
            'notes_standard': self.notes_standard,
            'theme': self.theme,
            'primary_color': self.primary_color,
            'logo_url': self.logo_url,
            'show_tva': self.show_tva,
            'show_discount': self.show_discount,
            'show_notes': self.show_notes,
            'show_qr_code': self.show_qr_code,
            'default_items': self.default_items,
        }
