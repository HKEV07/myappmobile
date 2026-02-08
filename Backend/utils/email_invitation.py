"""
Utilitaire pour l'envoi d'emails d'invitation via Azure Communication Services
"""
from azure.communication.email import EmailClient
from django.template.loader import render_to_string
import os


def send_invitation_email(email, nom_client, cabinet_name):
    """
    Envoie un email d'invitation à un client via Azure Communication Services
    
    Args:
        email: Email du client
        nom_client: Nom du client (nom de l'entreprise)
        cabinet_name: Nom du cabinet
    """
    try:
        print(f"\n{'='*60}")
        print("=== ENVOI EMAIL D'INVITATION CLIENT ===")
        print(f"{'='*60}")
        print(f"📧 Destinataire: {email}")
        print(f"🏢 Client: {nom_client}")
        print(f"🏛️ Cabinet: {cabinet_name}")
        
        # Charger les variables d'environnement
        connection_string = os.getenv("AZURE_COMMUNICATION_CONNECTION_STRING")
        sender_email = os.getenv("SENDER_EMAIL")

        if not connection_string:
            raise ValueError("❌ AZURE_COMMUNICATION_CONNECTION_STRING n'est pas définie dans .env")
        
        if not sender_email:
            raise ValueError("❌ SENDER_EMAIL n'est pas définie dans .env")

        print(f"📤 Expéditeur: {sender_email}")

        # Créer le client Azure Communication Email
        email_client = EmailClient.from_connection_string(connection_string)
        print("✅ Client Azure Communication Email créé")

        # Charger le contenu HTML de l'email
        html_content = render_to_string('emails/invitation_email_template.html', {
            'client_name': nom_client,
            'cabinet_name': cabinet_name,
            'client_email': email
        })
        print("✅ Template HTML chargé")

        # Construire le message
        message = {
            "content": {
                "subject": f"🎉 Invitation à rejoindre {cabinet_name}",
                "plainText": f"""
Bonjour {nom_client},

Vous avez été invité à rejoindre la plateforme du cabinet {cabinet_name}.

Cliquez sur le lien dans l'email HTML pour créer votre compte et accéder à votre espace client.

Cordialement,
L'équipe {cabinet_name}
                """.strip(),
                "html": html_content
            },
            "recipients": {
                "to": [
                    {
                        "address": email,
                        "displayName": nom_client
                    }
                ]
            },
            "senderAddress": sender_email
        }

        print("📨 Envoi de l'email en cours...")
        
        # Envoyer l'email
        poller = email_client.begin_send(message)
        result = poller.result()
        
        print(f"✅ Email envoyé avec succès!")
        print(f"📬 Message ID: {result['id']}")
        print(f"📊 Status: {result['status']}")
        print(f"{'='*60}\n")
        
        return True

    except ValueError as ve:
        print(f"❌ Erreur de configuration : {str(ve)}")
        print(f"{'='*60}\n")
        return False
        
    except Exception as e:
        print(f"❌ Échec de l'envoi de l'email : {str(e)}")
        print(f"Type d'erreur: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        print(f"{'='*60}\n")
        return False


def send_collaborateur_invitation_email(email, nom_complet, cabinet_name, temp_password, entreprises):
    """
    Envoie un email d'invitation à un collaborateur avec son mot de passe temporaire
    via Azure Communication Services
    
    Args:
        email: Email du collaborateur
        nom_complet: Nom complet du collaborateur
        cabinet_name: Nom du cabinet
        temp_password: Mot de passe temporaire généré
        entreprises: Liste des noms d'entreprises assignées
    """
    try:
        print(f"\n{'='*60}")
        print("=== ENVOI EMAIL D'INVITATION COLLABORATEUR ===")
        print(f"{'='*60}")
        print(f"📧 Destinataire: {email}")
        print(f"👤 Collaborateur: {nom_complet}")
        print(f"🏛️ Cabinet: {cabinet_name}")
        print(f"🔑 Mot de passe temporaire: {temp_password}")
        print(f"🏢 Entreprises: {', '.join(entreprises) if entreprises else 'Aucune'}")
        
        # Charger les variables d'environnement
        connection_string = os.getenv("AZURE_COMMUNICATION_CONNECTION_STRING")
        sender_email = os.getenv("SENDER_EMAIL")
        frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000")

        if not connection_string:
            raise ValueError("❌ AZURE_COMMUNICATION_CONNECTION_STRING n'est pas définie dans .env")
        
        if not sender_email:
            raise ValueError("❌ SENDER_EMAIL n'est pas définie dans .env")

        print(f"📤 Expéditeur: {sender_email}")

        # Créer le client Azure Communication Email
        email_client = EmailClient.from_connection_string(connection_string)
        print("✅ Client Azure Communication Email créé")

        # Construire la liste des entreprises pour le HTML
        entreprises_html = ""
        if entreprises:
            entreprises_html = "<ul style='margin: 10px 0; padding-left: 20px;'>"
            for ent in entreprises:
                entreprises_html += f"<li style='margin: 5px 0;'>{ent}</li>"
            entreprises_html += "</ul>"

        # Contenu HTML de l'email
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333; margin: 0; padding: 0;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #e0e0e0; border-radius: 10px; background-color: #ffffff;">
        <div style="text-align: center; margin-bottom: 30px; padding: 20px; background: linear-gradient(135deg, #00B9E8 0%, #0099CC 100%); border-radius: 8px;">
            <h1 style="color: #ffffff; margin: 0; font-size: 28px;">🎉 Bienvenue chez {cabinet_name}</h1>
        </div>
        
        <p style="font-size: 16px;">Bonjour <strong>{nom_complet}</strong>,</p>
        
        <p style="font-size: 15px;">Nous sommes ravis de vous accueillir en tant que <strong>collaborateur</strong> de notre cabinet.</p>
        
        <p style="font-size: 15px;">Votre compte a été créé avec succès. Voici vos identifiants de connexion :</p>
        
        <div style="margin: 30px 0; padding: 25px; background-color: #f8f9fa; border-left: 4px solid #00B9E8; border-radius: 5px;">
            <p style="margin: 0 0 15px 0; font-size: 15px;">
                <strong>📧 Email :</strong><br>
                <code style="background: #e9ecef; padding: 6px 12px; border-radius: 3px; display: inline-block; margin-top: 5px; font-size: 14px;">{email}</code>
            </p>
            <p style="margin: 0; font-size: 15px;">
                <strong>🔑 Mot de passe :</strong><br>
                <code style="background: #e9ecef; padding: 6px 12px; border-radius: 3px; display: inline-block; margin-top: 5px; font-size: 16px; font-weight: bold; letter-spacing: 1px;">{temp_password}</code>
            </p>
        </div>
        
        <div style="margin: 25px 0; padding: 20px; background-color: #fff3cd; border-left: 4px solid #ffc107; border-radius: 5px;">
            <p style="margin: 0; color: #856404; font-size: 14px;">
                <strong>⚠️ Important :</strong> Pour des raisons de sécurité, vous <strong>devrez changer ce mot de passe</strong> lors de votre première connexion.
            </p>
        </div>
        
        {f"<div style='margin: 25px 0; padding: 20px; background-color: #f0f9ff; border-left: 4px solid #00B9E8; border-radius: 5px;'><p style='margin: 0 0 10px 0; font-weight: bold; font-size: 15px;'>🏢 Entreprises assignées :</p>{entreprises_html}</div>" if entreprises_html else ""}
        
        <div style="margin: 40px 0; text-align: center;">
            <a href="{frontend_url}/auth/login" 
               style="display: inline-block; padding: 15px 40px; background-color: #00B9E8; color: white; text-decoration: none; border-radius: 8px; font-weight: bold; font-size: 16px; box-shadow: 0 4px 6px rgba(0, 185, 232, 0.3);">
                🚀 Se connecter maintenant
            </a>
        </div>
        
        <hr style="border: none; border-top: 1px solid #e0e0e0; margin: 30px 0;">
        
        <p style="font-size: 14px; color: #666; line-height: 1.5;">
            Si vous avez des questions ou besoin d'aide pour accéder à votre compte, n'hésitez pas à nous contacter.
        </p>
        
        <p style="margin-top: 30px; color: #666; font-size: 14px;">
            Cordialement,<br>
            <strong>L'équipe {cabinet_name}</strong>
        </p>
        
        <div style="margin-top: 40px; padding-top: 20px; border-top: 1px solid #e0e0e0; text-align: center; font-size: 12px; color: #999;">
            <p style="margin: 5px 0;">Cet email a été envoyé automatiquement, merci de ne pas y répondre.</p>
        </div>
    </div>
</body>
</html>
        """

        # Contenu texte brut
        plain_text = f"""
Bienvenue chez {cabinet_name}

Bonjour {nom_complet},

Nous sommes ravis de vous accueillir en tant que collaborateur de notre cabinet.

Votre compte a été créé avec succès. Voici vos identifiants de connexion :

📧 Email : {email}
🔑 Mot de passe : {temp_password}

⚠️ IMPORTANT : Pour des raisons de sécurité, vous DEVREZ changer ce mot de passe lors de votre première connexion.

{"🏢 Entreprises assignées : " + ", ".join(entreprises) if entreprises else ""}

Connectez-vous sur : {frontend_url}/auth/login

Si vous avez des questions ou besoin d'aide, n'hésitez pas à nous contacter.

Cordialement,
L'équipe {cabinet_name}
        """.strip()

        # Construire le message
        message = {
            "content": {
                "subject": f"🎉 Bienvenue chez {cabinet_name} - Vos accès collaborateur",
                "plainText": plain_text,
                "html": html_content
            },
            "recipients": {
                "to": [
                    {
                        "address": email,
                        "displayName": nom_complet
                    }
                ]
            },
            "senderAddress": sender_email
        }

        print("📨 Envoi de l'email en cours...")
        
        # Envoyer l'email
        poller = email_client.begin_send(message)
        result = poller.result()
        
        print(f"✅ Email envoyé avec succès!")
        print(f"📬 Message ID: {result['id']}")
        print(f"📊 Status: {result['status']}")
        print(f"{'='*60}\n")
        
        return True

    except ValueError as ve:
        print(f"❌ Erreur de configuration : {str(ve)}")
        print(f"{'='*60}\n")
        return False
        
    except Exception as e:
        print(f"❌ Échec de l'envoi de l'email : {str(e)}")
        print(f"Type d'erreur: {type(e).__name__}")
        import traceback
        traceback.print_exc()
        print(f"{'='*60}\n")
        return False