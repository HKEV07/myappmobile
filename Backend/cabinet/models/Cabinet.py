# """
# Modèles Django adaptés à votre structure de base de données
# Réutilise vos tables existantes avec des extensions pour le module Cabinet
# """
# from django.db import models
# from django.core.validators import EmailValidator

# #
# class Cabinet(models.Model):
#     """Table cabinets - Nouveaux cabinets comptables"""
#     nom = models.CharField(max_length=255)
#     email = models.EmailField(unique=True, validators=[EmailValidator()])
#     telephone = models.CharField(max_length=20, blank=True, null=True)
#     adresse = models.TextField(blank=True, null=True)
#     ville = models.CharField(max_length=100, blank=True, null=True)
#     code_postal = models.CharField(max_length=10, blank=True, null=True)
#     pays = models.CharField(max_length=100, default='Maroc')
#     logo = models.CharField(max_length=500, blank=True, null=True)
#     actif = models.BooleanField(default=True)
#     date_creation = models.DateTimeField(auto_now_add=True)
#     date_modification = models.DateTimeField(auto_now=True)
    
#     class Meta:
#         db_table = 'cabinets'
#         verbose_name = 'Cabinet'
#         verbose_name_plural = 'Cabinets'
    
#     def __str__(self):
#         return self.nom
