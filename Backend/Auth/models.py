# # auth_app/models.py

# from django.db import models
# from django.contrib.auth.models import AbstractBaseUser, BaseUserManager

# class Entreprise(models.Model):
#     nom = models.CharField(max_length=255)
#     workspace = models.CharField(max_length=255)
#     # Add more fields if needed

# class CustomUserManager(BaseUserManager):
#     def create_user(self, email, password=None, **extra_fields):
#         if not email:
#             raise ValueError("Email is required")
#         email = self.normalize_email(email)
#         user = self.model(email=email, **extra_fields)
#         user.set_password(password)  # Uses Django’s bcrypt
#         user.save(using=self._db)
#         return user


from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager

class CustomUserManager(BaseUserManager):
	def create_user(self, email, password=None, **extra_fields):
		if not email:
			raise ValueError("Email is required")
		email = self.normalize_email(email)
		user = self.model(email=email, **extra_fields)
		user.set_password(password)  # Uses Django’s bcrypt
		user.save(using=self._db)
		return user

class User(AbstractBaseUser):
	email = models.EmailField(unique=True)
	first_name = models.CharField(max_length=100)
	last_name = models.CharField(max_length=100)
	phone = models.CharField(max_length=20, blank=True)
	city = models.CharField(max_length=100, blank=True)
	role = models.CharField(max_length=50)
	address = models.TextField(blank=True)
	must_change_password = models.BooleanField(default=False)
	created_at = models.DateTimeField(auto_now_add=True)
	
	# Lien vers Entreprise
	entreprise = models.ForeignKey(
		'Entreprises.Entreprises',
		on_delete=models.SET_NULL,
		null=True,
		blank=True,
		related_name='users',
		help_text="Entreprise de l'utilisateur"
	)

	USERNAME_FIELD = 'email'
	REQUIRED_FIELDS = []

	objects = CustomUserManager()

# class UtilisateursEntreprises(models.Model):
#     user = models.ForeignKey(User, on_delete=models.CASCADE)
#     entreprise = models.ForeignKey(Entreprise, on_delete=models.CASCADE)
