# utils/email_sender.py
from azure.communication.email import EmailClient
import os
import base64
import logging

# Configuration du logger
logger = logging.getLogger('email_sender')

sender_address = os.environ.get("SENDER_EMAIL")

logger.info(f"Email sender configuré: {sender_address}")

def send_welcome_email(to_email: str, first_name: str, password: str):
    logger.info(f"=== DÉBUT send_welcome_email ===")
    logger.info(f"Destinataire: {to_email}, Prénom: {first_name}")
    
    connection_string = os.environ.get("AZURE_COMMUNICATION_CONNECTION_STRING")
    if not connection_string:
        logger.error("❌ Missing AZURE_COMMUNICATION_CONNECTION_STRING")
        raise ValueError("Missing AZURE_COMMUNICATION_CONNECTION_STRING")
    
    logger.debug(f"Connection string trouvée (premiers 20 chars): {connection_string[:20]}...")
 
    email_client = EmailClient.from_connection_string(connection_string)
    logger.debug("✅ Email client créé")
 
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Bienvenue sur Claris</title>
    </head>
    <body style="margin: 0; padding: 0; background-color: #f8fafc; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; padding: 40px 20px;">
            <tr>
                <td align="center">
                    <table width="600" cellpadding="0" cellspacing="0" style="max-width: 600px; background-color: #ffffff; border-radius: 12px; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08); overflow: hidden;">
                       
                        <!-- Header avec gradient -->
                        <tr>
                            <td style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 40px 30px; text-align: center;">
                                <h1 style="color: #ffffff; font-size: 28px; font-weight: 600; margin: 0; text-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                                    Bienvenue sur Claris
                                </h1>
                                <p style="color: rgba(255,255,255,0.9); font-size: 16px; margin: 10px 0 0 0;">
                                    Votre plateforme de gestion professionnelle
                                </p>
                            </td>
                        </tr>
                       
                        <!-- Corps du message -->
                        <tr>
                            <td style="padding: 40px 30px;">
                                <div style="margin-bottom: 30px;">
                                    <p style="color: #334155; font-size: 16px; line-height: 1.6; margin: 0 0 16px 0;">
                                        Bonjour <strong style="color: #667eea;">{first_name}</strong>,
                                    </p>
                                    <p style="color: #64748b; font-size: 15px; line-height: 1.6; margin: 0;">
                                        Nous sommes ravis de vous accueillir sur Claris. Votre compte a été créé avec succès et vous pouvez dès maintenant accéder à votre espace personnel.
                                    </p>
                                </div>
                               
                                <!-- Bloc identifiants -->
                                <div style="background: linear-gradient(135deg, #f1f5f9 0%, #e2e8f0 100%); border-left: 4px solid #667eea; border-radius: 8px; padding: 24px; margin: 30px 0;">
                                    <h3 style="color: #334155; font-size: 16px; font-weight: 600; margin: 0 0 16px 0; display: flex; align-items: center;">
                                        <span style="margin-right: 8px;">🔐</span> Vos identifiants de connexion
                                    </h3>
                                    <div style="background-color: #ffffff; border-radius: 6px; padding: 16px; border: 1px solid #e2e8f0;">
                                        <div style="margin-bottom: 12px;">
                                            <span style="color: #64748b; font-size: 13px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.5px;">Email</span><br>
                                            <span style="color: #334155; font-size: 15px; font-weight: 600; font-family: 'Courier New', monospace;">{to_email}</span>
                                        </div>
                                        <div>
                                            <span style="color: #64748b; font-size: 13px; font-weight: 500; text-transform: uppercase; letter-spacing: 0.5px;">Mot de passe temporaire</span><br>
                                            <span style="color: #334155; font-size: 15px; font-weight: 600; font-family: 'Courier New', monospace; background-color: #fef3c7; padding: 2px 6px; border-radius: 4px;">{password}</span>
                                        </div>
                                    </div>
                                </div>
                               
                                <!-- Instructions -->
                                <div style="margin: 30px 0;">
                                    <h3 style="color: #334155; font-size: 16px; font-weight: 600; margin: 0 0 16px 0; display: flex; align-items: center;">
                                        <span style="margin-right: 8px;">📋</span> Étapes de première connexion
                                    </h3>
                                    <div style="color: #64748b; font-size: 15px; line-height: 1.6;">
                                        <div style="display: flex; align-items: flex-start; margin-bottom: 12px;">
                                            <div style="background-color: #667eea; color: #ffffff; border-radius: 50%; width: 20px; height: 20px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600; margin-right: 12px; margin-top: 2px; flex-shrink: 0;">1</div>
                                            <span>Connectez-vous à votre espace Claris avec les identifiants ci-dessus</span>
                                        </div>
                                        <div style="display: flex; align-items: flex-start; margin-bottom: 12px;">
                                            <div style="background-color: #667eea; color: #ffffff; border-radius: 50%; width: 20px; height: 20px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600; margin-right: 12px; margin-top: 2px; flex-shrink: 0;">2</div>
                                            <span>Modifiez votre mot de passe temporaire (obligatoire pour la sécurité)</span>
                                        </div>
                                        <div style="display: flex; align-items: flex-start;">
                                            <div style="background-color: #667eea; color: #ffffff; border-radius: 50%; width: 20px; height: 20px; display: flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 600; margin-right: 12px; margin-top: 2px; flex-shrink: 0;">3</div>
                                            <span>Explorez votre tableau de bord et personnalisez votre profil</span>
                                        </div>
                                    </div>
                                </div>
                               
                                <!-- Note de sécurité -->
                                <div style="background-color: #fef7cd; border: 1px solid #fde047; border-radius: 6px; padding: 16px; margin: 30px 0;">
                                    <div style="display: flex; align-items: flex-start;">
                                        <span style="color: #eab308; font-size: 18px; margin-right: 8px;">⚠️</span>
                                        <div>
                                            <strong style="color: #a16207; font-size: 14px;">Important</strong><br>
                                            <span style="color: #a16207; font-size: 13px; line-height: 1.4;">
                                                Pour votre sécurité, ce mot de passe temporaire expire dans 24 heures. Veuillez vous connecter et le modifier dès que possible.
                                            </span>
                                        </div>
                                    </div>
                                </div>
                               
                                <div style="margin-top: 30px;">
                                    <p style="color: #64748b; font-size: 15px; line-height: 1.6; margin: 0 0 8px 0;">
                                        Notre équipe support reste à votre disposition pour toute question ou assistance.
                                    </p>
                                    <p style="color: #334155; font-size: 15px; line-height: 1.6; margin: 0; font-weight: 500;">
                                        Excellente journée,<br>
                                        <span style="color: #667eea;">L'équipe Claris</span>
                                    </p>
                                </div>
                            </td>
                        </tr>
                       
                        <!-- Footer -->
                        <tr>
                            <td style="background-color: #f8fafc; padding: 30px; text-align: center; border-top: 1px solid #e2e8f0;">
                                <p style="color: #64748b; font-size: 13px; margin: 0 0 8px 0;">
                                    © 2025 Claris. Tous droits réservés.
                                </p>
                                <p style="color: #94a3b8; font-size: 12px; margin: 0;">
                                    Si vous n'êtes pas à l'origine de cette demande, veuillez ignorer cet email.
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
 
    plain_text_content = f"""
        BIENVENUE SUR CLARIS
        ====================
 
        Bonjour {first_name},
 
        Nous sommes ravis de vous accueillir sur Claris. Votre compte a été créé avec succès.
 
        VOS IDENTIFIANTS DE CONNEXION :
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        📧 Email : {to_email}
        🔐 Mot de passe temporaire : {password}
 
        ÉTAPES DE PREMIÈRE CONNEXION :
        ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
        1. Connectez-vous à votre espace Claris
        2. Modifiez votre mot de passe temporaire (obligatoire)  
        3. Explorez votre tableau de bord
 
        ⚠️  IMPORTANT : Ce mot de passe expire dans 24 heures.
 
        Notre équipe support reste à votre disposition.
 
        Excellente journée,
        L'équipe Claris
 
        © 2025 Claris. Tous droits réservés.
    """
 
    message = {
        "senderAddress": sender_address,
        "recipients": {"to": [{"address": to_email}]},
        "content": {
            "subject": "🎉 Bienvenue sur Claris - Votre compte est prêt",
            "html": html_content,
            "plainText": plain_text_content,
        },
    }
    
    try:
        logger.debug(f"Envoi du message à {to_email}")
        logger.debug(f"Message: {message}")
        poller = email_client.begin_send(message)
        result = poller.result()
        logger.info(f"✅ Email de bienvenue envoyé avec succès. ID: {result}")
        print("✅ Email de bienvenue envoyé :", result)
        return result
    except Exception as e:
        logger.error(f"❌ Erreur lors de l'envoi du welcome email: {str(e)}", exc_info=True)
        raise
 
 
def send_validation_email(to_email: str, validation_code: str):
    logger.info(f"=== DÉBUT send_validation_email ===")
    logger.info(f"Destinataire: {to_email}, Code: {validation_code}")
    
    connection_string = os.environ.get("AZURE_COMMUNICATION_CONNECTION_STRING")
    if not connection_string:
        logger.error("❌ Missing AZURE_COMMUNICATION_CONNECTION_STRING")
        raise ValueError("Missing AZURE_COMMUNICATION_CONNECTION_STRING")
 
    email_client = EmailClient.from_connection_string(connection_string)
    logger.debug("✅ Email client créé")
 
    html_content = f"""
    <!DOCTYPE html>>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Validation de votre email</title>
    </head>
    <body style="margin: 0; padding: 0; background-color: #f8fafc; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; padding: 40px 20px;">
            <tr>
                <td align="center">
                    <table width="600" cellpadding="0" cellspacing="0" style="max-width: 600px; background-color: #ffffff; border-radius: 12px; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08); overflow: hidden;">
                       
                                               
                        <!-- Corps du message -->
                        <tr>
                            <td style="padding: 40px 30px;">
                                <div style="margin-bottom: 30px;">
                                    <p style="color: #334155; font-size: 16px; line-height: 1.6; margin: 0 0 16px 0;">
                                        Bonjour,
                                    </p>
                                    <p style="color: #64748b; font-size: 15px; line-height: 1.6; margin: 0;">
                                        Vous avez demandé à rejoindre la plateforme Claris. Pour finaliser votre inscription, veuillez valider votre adresse email en utilisant le code ci-dessous.
                                    </p>
                                </div>
                               
                                <!-- Code de validation -->
                                <div style="background: linear-gradient(135deg, #ecfdf5 0%, #d1fae5 100%); border: 2px solid #10b981; border-radius: 12px; padding: 30px; margin: 30px 0; text-align: center;">
                                    <h3 style="color: #065f46; font-size: 16px; font-weight: 600; margin: 0 0 16px 0;">
                                        Votre code de validation
                                    </h3>
                                    <div style="background-color: #ffffff; border: 2px solid #10b981; border-radius: 8px; padding: 20px; margin: 16px 0;">
                                        <span style="font-family: 'Courier New', monospace; font-size: 32px; font-weight: 700; color: #059669; letter-spacing: 4px; display: block;">{validation_code}</span>
                                    </div>
                                    <p style="color: #047857; font-size: 13px; margin: 16px 0 0 0; font-style: italic;">
                                        Ce code est valide pendant 15 minutes
                                    </p>
                                </div>
                               
                                <!-- Instructions -->
                                <div style="background-color: #f1f5f9; border-radius: 8px; padding: 20px; margin: 30px 0;">
                                    <h4 style="color: #334155; font-size: 15px; font-weight: 600; margin: 0 0 12px 0; display: flex; align-items: center;">
                                        <span style="margin-right: 8px;">ℹ️</span> Comment utiliser ce code
                                    </h4>
                                    <p style="color: #64748b; font-size: 14px; line-height: 1.5; margin: 0;">
                                        Saisissez ce code dans le formulaire de validation sur la page d'inscription de Claris. Une fois validé, vous recevrez vos identifiants de connexion par email.
                                    </p>
                                </div>
                               
                                <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #e2e8f0;">
                                    <p style="color: #64748b; font-size: 14px; line-height: 1.6; margin: 0 0 8px 0;">
                                        Si vous n'êtes pas à l'origine de cette demande, vous pouvez ignorer cet email en toute sécurité.
                                    </p>
                                    <p style="color: #334155; font-size: 15px; line-height: 1.6; margin: 0; font-weight: 500;">
                                        Cordialement,<br>
                                        <span style="color: #10b981;">L'équipe Claris</span>
                                    </p>
                                </div>
                            </td>
                        </tr>
                       
                        <!-- Footer -->
                        <tr>
                            <td style="background-color: #f8fafc; padding: 30px; text-align: center; border-top: 1px solid #e2e8f0;">
                                <p style="color: #64748b; font-size: 13px; margin: 0 0 8px 0;">
                                    © 2025 Claris. Tous droits réservés.
                                </p>
                                <p style="color: #94a3b8; font-size: 12px; margin: 0;">
                                    Cet email a été envoyé automatiquement, merci de ne pas y répondre.
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
 
    plain_text_content = f"""
        VALIDATION DE VOTRE EMAIL
        ==========================
 
        Bonjour,
 
        Vous avez demandé à rejoindre la plateforme Claris. Pour finaliser votre inscription, veuillez valider votre adresse email.
 
        VOTRE CODE DE VALIDATION :
        ━━━━━━━━━━━━━━━━━━━━━━━━━━
        {validation_code}
        ━━━━━━━━━━━━━━━━━━━━━━━━━━
 
        ⏰ Ce code est valide pendant 15 minutes.
 
        COMMENT L'UTILISER :
        Saisissez ce code dans le formulaire de validation sur la page d'inscription de Claris.
 
        Si vous n'êtes pas à l'origine de cette demande, ignorez cet email.
 
        Cordialement,
        L'équipe Claris
 
        © 2025 Claris. Tous droits réservés.
    """
 
    message = {
        "senderAddress": sender_address,
        "recipients": {"to": [{"address": to_email}]},
        "content": {
            "subject": "🎊 Validation de votre email - Code de vérification Claris",
            "html": html_content,
            "plainText": plain_text_content,
        },
    }
 
    try:
        logger.debug(f"Envoi du message de validation à {to_email}")
        logger.debug(f"Code de validation: {validation_code}")
        poller = email_client.begin_send(message)
        result = poller.result()
        logger.info(f"✅ Email de validation envoyé avec succès. ID: {result}")
        print("le code est",validation_code)
        print("✅ Email de validation envoyé :", result)
        return result
    except Exception as e:
        logger.error(f"❌ Erreur lors de l'envoi du validation email: {str(e)}", exc_info=True)
        raise
 
 
# ------------------------------
# Password reset email
# ------------------------------
def send_password_reset_email(to_email: str, reset_url: str):
    connection_string = os.environ.get("AZURE_COMMUNICATION_CONNECTION_STRING")
    if not connection_string:
        raise ValueError("Missing AZURE_COMMUNICATION_CONNECTION_STRING")

    email_client = EmailClient.from_connection_string(connection_string)

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Réinitialisation du mot de passe</title>
    </head>
    <body style="margin:0;padding:0;background-color:#f8fafc;font-family:'Segoe UI',Tahoma,Geneva,Verdana,sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color:#f8fafc;padding:40px 20px;">
            <tr>
                <td align="center">
                    <table width="600" cellpadding="0" cellspacing="0" style="max-width:600px;background:#ffffff;border-radius:12px;box-shadow:0 4px 20px rgba(0,0,0,0.08);overflow:hidden;">
                        <tr>
                            <td style="background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);padding:32px 28px;text-align:center;">
                                <h1 style="color:#fff;font-size:24px;font-weight:600;margin:0;">Réinitialisation du mot de passe</h1>
                                <p style="color:rgba(255,255,255,0.9);font-size:14px;margin:8px 0 0 0;">Demande de réinitialisation pour votre compte Claris</p>
                            </td>
                        </tr>
                        <tr>
                            <td style="padding:32px 28px;">
                                <p style="color:#334155;font-size:15px;line-height:1.6;margin:0 0 16px 0;">
                                    Vous avez demandé à réinitialiser votre mot de passe. Cliquez sur le bouton ci-dessous pour définir un nouveau mot de passe.
                                </p>
                                <div style="text-align:center;margin:24px 0;">
                                    <a href="{reset_url}" style="display:inline-block;background:#667eea;color:#ffffff;text-decoration:none;padding:12px 20px;border-radius:8px;font-weight:600;">Définir un nouveau mot de passe</a>
                                </div>
                                <p style="color:#64748b;font-size:13px;line-height:1.6;margin:16px 0 0 0;">
                                    Si le bouton ne fonctionne pas, copiez-collez ce lien dans votre navigateur :<br>
                                    <span style="color:#334155;word-break:break-all;">{reset_url}</span>
                                </p>
                                <p style="color:#64748b;font-size:13px;margin:16px 0 0 0;">Ce lien est valable pendant 60 minutes.</p>
                                <p style="color:#64748b;font-size:13px;margin:8px 0 0 0;">Si vous n'êtes pas à l'origine de cette demande, vous pouvez ignorer cet email.</p>
                            </td>
                        </tr>
                        <tr>
                            <td style="background-color:#f8fafc;padding:24px;text-align:center;border-top:1px solid #e2e8f0;">
                                <p style="color:#94a3b8;font-size:12px;margin:0;">© 2025 Claris. Tous droits réservés.</p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """

    plain_text_content = f"""
        RÉINITIALISATION DU MOT DE PASSE
        ================================

        Vous avez demandé à réinitialiser votre mot de passe.
        Ouvrez ce lien pour définir un nouveau mot de passe (valide 60 min):

        {reset_url}

        Si vous n'êtes pas à l'origine de cette demande, ignorez cet email.

        © 2025 Claris. Tous droits réservés.
    """

    message = {
        "senderAddress": sender_address,
        "recipients": {"to": [{"address": to_email}]},
        "content": {
            "subject": "🔒 Réinitialisation de votre mot de passe Claris",
            "html": html_content,
            "plainText": plain_text_content,
        },
    }

    poller = email_client.begin_send(message)
    result = poller.result()
    print("✅ Email de réinitialisation envoyé :", result)


def send_new_prestation_request_notification(comptable_email: str, client_name: str, prestations_list: list, montant_ttc: float):
    """
    Notifier le comptable qu'une nouvelle demande de prestation a été reçue
    """
    logger.info(f"=== Notification: Nouvelle demande de prestation ===")
    logger.info(f"Comptable: {comptable_email}, Client: {client_name}")
    
    connection_string = os.environ.get("AZURE_COMMUNICATION_CONNECTION_STRING")
    if not connection_string:
        raise ValueError("Missing AZURE_COMMUNICATION_CONNECTION_STRING")
    
    email_client = EmailClient.from_connection_string(connection_string)
    
    prestations_html = "".join([
        f"""<li style="margin-bottom: 8px; padding-bottom: 8px; border-bottom: 1px solid #e2e8f0;">
            <strong>{p.get('nom', 'Prestation')}</strong> - {p.get('prix', 0):.0f} MAD
        </li>"""
        for p in prestations_list
    ])
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Nouvelle demande de prestation</title>
    </head>
    <body style="margin: 0; padding: 0; background-color: #f8fafc; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; padding: 40px 20px;">
            <tr>
                <td align="center">
                    <table width="600" cellpadding="0" cellspacing="0" style="max-width: 600px; background-color: #ffffff; border-radius: 12px; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08); overflow: hidden;">
                        <tr>
                            <td style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 40px 30px; text-align: center;">
                                <h1 style="color: #ffffff; font-size: 24px; margin: 0; font-weight: 600;">
                                    📋 Nouvelle Demande de Prestation
                                </h1>
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 40px 30px;">
                                <p style="color: #334155; font-size: 16px; line-height: 1.6; margin: 0 0 24px 0;">
                                    Bonjour,
                                </p>
                                <p style="color: #334155; font-size: 16px; line-height: 1.6; margin: 0 0 24px 0;">
                                    Le client <strong>{client_name}</strong> a soumis une nouvelle demande de prestation.
                                </p>
                                
                                <div style="background-color: #f1f5f9; border-left: 4px solid #667eea; padding: 20px; margin: 24px 0; border-radius: 8px;">
                                    <h3 style="color: #667eea; font-size: 16px; margin: 0 0 16px 0; font-weight: 600;">
                                        📝 Prestations demandées
                                    </h3>
                                    <ul style="list-style: none; margin: 0; padding: 0; color: #334155;">
                                        {prestations_html}
                                    </ul>
                                </div>
                                
                                <div style="background-color: #f0fdf4; border-left: 4px solid #10b981; padding: 16px; margin: 24px 0; border-radius: 8px; display: flex; justify-content: space-between; align-items: center;">
                                    <span style="color: #166534; font-size: 16px; font-weight: 600;">Montant TTC:</span>
                                    <span style="color: #10b981; font-size: 20px; font-weight: 700;">{montant_ttc:.2f} MAD</span>
                                </div>
                                
                                <p style="color: #64748b; font-size: 14px; line-height: 1.6; margin: 24px 0 0 0;">
                                    Veuillez vous connecter à Claris pour consulter les détails complets et mettre à jour le statut de la demande.
                                </p>
                            </td>
                        </tr>
                        <tr>
                            <td style="background-color: #f8fafc; padding: 30px; text-align: center; border-top: 1px solid #e2e8f0;">
                                <p style="color: #94a3b8; font-size: 12px; margin: 0;">
                                    © 2025 Claris. Tous droits réservés.
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    
    plain_text_content = f"""
    NOUVELLE DEMANDE DE PRESTATION
    ==============================
    
    Bonjour,
    
    Le client {client_name} a soumis une nouvelle demande de prestation.
    
    PRESTATIONS DEMANDÉES:
    {chr(10).join([f'  - {p.get("nom", "Prestation")} ({p.get("prix", 0):.0f} MAD)' for p in prestations_list])}
    
    MONTANT TTC: {montant_ttc:.2f} MAD
    
    Veuillez vous connecter à Claris pour consulter les détails complets.
    
    © 2025 Claris. Tous droits réservés.
    """
    
    message = {
        "senderAddress": sender_address,
        "recipients": {"to": [{"address": comptable_email}]},
        "content": {
            "subject": f"📋 Nouvelle demande de prestation - {client_name}",
            "html": html_content,
            "plainText": plain_text_content,
        },
    }
    
    try:
        poller = email_client.begin_send(message)
        result = poller.result()
        logger.info(f"✅ Email notification comptable envoyé: {result}")
        return result
    except Exception as e:
        logger.error(f"❌ Erreur envoi notification comptable: {str(e)}")
        raise


def send_prestation_comment_notification(client_email: str, client_name: str, comptable_name: str, commentaire: str):
    """
    Notifier le client qu'un commentaire a été ajouté par le comptable
    """
    logger.info(f"=== Notification: Nouveau commentaire ===")
    logger.info(f"Client: {client_email}, Comptable: {comptable_name}")
    
    connection_string = os.environ.get("AZURE_COMMUNICATION_CONNECTION_STRING")
    if not connection_string:
        raise ValueError("Missing AZURE_COMMUNICATION_CONNECTION_STRING")
    
    email_client = EmailClient.from_connection_string(connection_string)
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Nouveau commentaire sur votre demande</title>
    </head>
    <body style="margin: 0; padding: 0; background-color: #f8fafc; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f8fafc; padding: 40px 20px;">
            <tr>
                <td align="center">
                    <table width="600" cellpadding="0" cellspacing="0" style="max-width: 600px; background-color: #ffffff; border-radius: 12px; box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08); overflow: hidden;">
                        <tr>
                            <td style="background: linear-gradient(135deg, #10b981 0%, #059669 100%); padding: 40px 30px; text-align: center;">
                                <h1 style="color: #ffffff; font-size: 24px; margin: 0; font-weight: 600;">
                                    💬 Nouveau Commentaire
                                </h1>
                            </td>
                        </tr>
                        <tr>
                            <td style="padding: 40px 30px;">
                                <p style="color: #334155; font-size: 16px; line-height: 1.6; margin: 0 0 24px 0;">
                                    Bonjour {client_name},
                                </p>
                                <p style="color: #334155; font-size: 16px; line-height: 1.6; margin: 0 0 24px 0;">
                                    <strong>{comptable_name}</strong> a ajouté un commentaire à votre demande de prestation.
                                </p>
                                
                                <div style="background-color: #f1f5f9; border-left: 4px solid #10b981; padding: 20px; margin: 24px 0; border-radius: 8px; line-height: 1.8;">
                                    <p style="color: #334155; font-size: 15px; margin: 0; white-space: pre-wrap; word-wrap: break-word;">
                                        {commentaire}
                                    </p>
                                </div>
                                
                                <p style="color: #64748b; font-size: 14px; line-height: 1.6; margin: 24px 0 0 0;">
                                    Connectez-vous à Claris pour voir tous les commentaires et l'état de votre demande.
                                </p>
                            </td>
                        </tr>
                        <tr>
                            <td style="background-color: #f8fafc; padding: 30px; text-align: center; border-top: 1px solid #e2e8f0;">
                                <p style="color: #94a3b8; font-size: 12px; margin: 0;">
                                    © 2025 Claris. Tous droits réservés.
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """
    
    plain_text_content = f"""
    NOUVEAU COMMENTAIRE SUR VOTRE DEMANDE
    =====================================
    
    Bonjour {client_name},
    
    {comptable_name} a ajouté un commentaire à votre demande de prestation:
    
    {commentaire}
    
    Connectez-vous à Claris pour consulter les détails complets de votre demande.
    
    © 2025 Claris. Tous droits réservés.
    """
    
    message = {
        "senderAddress": sender_address,
        "recipients": {"to": [{"address": client_email}]},
        "content": {
            "subject": f"💬 {comptable_name} a commenté votre demande de prestation",
            "html": html_content,
            "plainText": plain_text_content,
        },
    }
    
    try:
        poller = email_client.begin_send(message)
        result = poller.result()
        logger.info(f"✅ Email notification client envoyé: {result}")
        return result
    except Exception as e:
        logger.error(f"❌ Erreur envoi notification client: {str(e)}")
        raise
