from django.db import models
from django.contrib.auth.models import User as DjangoUser


# UserProfile pour étendre Django User natif
class UserProfile(models.Model):
	"""Extension de Django User avec entreprise"""
	user = models.OneToOneField(DjangoUser, on_delete=models.CASCADE, related_name='profile')
	entreprise = models.ForeignKey(
		'Entreprises.Entreprises',
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='django_users'
	)
	
	def __str__(self):
		return f"{self.user.email} - {self.entreprise}"
	
	class Meta:
		db_table = 'auth_userprofile'
