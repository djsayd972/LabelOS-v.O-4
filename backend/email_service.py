# Email Service for LabelOS
# Real email sending using Resend API
# In INTERNAL mode (no RESEND_API_KEY), emails are logged but not sent

import os
import asyncio
import logging
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

# Conditional import for resend
try:
    import resend
    RESEND_AVAILABLE = True
except ImportError:
    logger.warning("resend module not installed - emails will be logged only")
    resend = None
    RESEND_AVAILABLE = False

# Initialize Resend (optional - may be empty in INTERNAL mode)
RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "").strip()
if RESEND_AVAILABLE and RESEND_API_KEY:
    resend.api_key = RESEND_API_KEY
SENDER_EMAIL = os.environ.get("SENDER_EMAIL", "onboarding@resend.dev")

# Check if email service is available
EMAIL_ENABLED = bool(RESEND_API_KEY) and RESEND_AVAILABLE
if not EMAIL_ENABLED:
    logger.warning("Email service disabled - missing RESEND_API_KEY or resend module")

class EmailService:
    """Real email service using Resend - gracefully degrades in INTERNAL mode"""
    
    @staticmethod
    async def send_email(
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None
    ) -> dict:
        """Send an email using Resend API (or log if not configured)"""
        
        # If Resend not configured, just log the email
        if not EMAIL_ENABLED:
            logger.info(f"[EMAIL DISABLED] Would send to {to_email}: {subject}")
            return {"success": True, "email_id": "disabled", "mode": "internal"}
        
        params = {
            "from": f"LabelOS <{SENDER_EMAIL}>",
            "to": [to_email],
            "subject": subject,
            "html": html_content
        }
        
        if text_content:
            params["text"] = text_content
        
        try:
            # Run sync SDK in thread to keep FastAPI non-blocking
            result = await asyncio.to_thread(resend.Emails.send, params)
            logger.info(f"Email sent to {to_email}: {result.get('id')}")
            return {"success": True, "email_id": result.get("id")}
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return {"success": False, "error": str(e)}
    
    @staticmethod
    async def send_invitation_email(
        to_email: str,
        invite_link: str,
        inviter_name: str,
        workspace_name: str,
        role: str
    ) -> dict:
        """Send invitation email to new team member or artist"""
        
        role_description = {
            "admin": "administrateur avec accès complet",
            "manager": "manager pouvant gérer les artistes et projets",
            "viewer": "membre avec accès en lecture",
            "artist": "artiste avec accès à vos projets"
        }.get(role, role)
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #0a0a0f;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #0a0a0f; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background: linear-gradient(135deg, #1a1a24 0%, #15151e 100%); border-radius: 16px; border: 1px solid rgba(0, 224, 198, 0.2);">
                    <!-- Header -->
                    <tr>
                        <td style="padding: 40px 40px 20px 40px; text-align: center;">
                            <h1 style="color: #00E0C6; font-size: 28px; margin: 0; font-weight: 700;">LabelOS</h1>
                            <p style="color: rgba(255,255,255,0.5); font-size: 14px; margin: 8px 0 0 0;">Music Label Management Platform</p>
                        </td>
                    </tr>
                    
                    <!-- Content -->
                    <tr>
                        <td style="padding: 20px 40px;">
                            <h2 style="color: #ffffff; font-size: 24px; margin: 0 0 20px 0; font-weight: 600;">
                                Vous êtes invité(e) ! 🎉
                            </h2>
                            <p style="color: rgba(255,255,255,0.8); font-size: 16px; line-height: 1.6; margin: 0 0 20px 0;">
                                <strong style="color: #00E0C6;">{inviter_name}</strong> vous invite à rejoindre 
                                <strong style="color: #ffffff;">{workspace_name}</strong> sur LabelOS en tant que 
                                <strong style="color: #00E0C6;">{role_description}</strong>.
                            </p>
                            <p style="color: rgba(255,255,255,0.6); font-size: 14px; line-height: 1.6; margin: 0 0 30px 0;">
                                LabelOS est une plateforme de gestion de label musical qui vous permet de collaborer 
                                sur les projets, gérer les sorties et suivre les tâches de votre équipe.
                            </p>
                        </td>
                    </tr>
                    
                    <!-- CTA Button -->
                    <tr>
                        <td style="padding: 0 40px 30px 40px;" align="center">
                            <a href="{invite_link}" style="display: inline-block; background: linear-gradient(135deg, #00E0C6, #00B4A0); color: #0a0a0f; text-decoration: none; padding: 16px 40px; border-radius: 8px; font-weight: 600; font-size: 16px;">
                                Accepter l'invitation
                            </a>
                        </td>
                    </tr>
                    
                    <!-- Link fallback -->
                    <tr>
                        <td style="padding: 0 40px 30px 40px;">
                            <p style="color: rgba(255,255,255,0.5); font-size: 12px; margin: 0; word-break: break-all;">
                                Si le bouton ne fonctionne pas, copiez ce lien:<br>
                                <a href="{invite_link}" style="color: #00E0C6;">{invite_link}</a>
                            </p>
                        </td>
                    </tr>
                    
                    <!-- Footer -->
                    <tr>
                        <td style="padding: 20px 40px; border-top: 1px solid rgba(255,255,255,0.1);">
                            <p style="color: rgba(255,255,255,0.4); font-size: 12px; margin: 0; text-align: center;">
                                Cette invitation expire dans 7 jours.<br>
                                Si vous n'avez pas demandé cette invitation, ignorez cet email.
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
        
        text_content = f"""
Vous êtes invité(e) à rejoindre {workspace_name} sur LabelOS!

{inviter_name} vous invite en tant que {role_description}.

Pour accepter l'invitation, cliquez sur ce lien:
{invite_link}

Cette invitation expire dans 7 jours.
"""
        
        return await EmailService.send_email(
            to_email=to_email,
            subject=f"Invitation à rejoindre {workspace_name} sur LabelOS",
            html_content=html_content,
            text_content=text_content
        )
    
    @staticmethod
    async def send_welcome_email(
        to_email: str,
        user_name: str,
        workspace_name: str
    ) -> dict:
        """Send welcome email after registration"""
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif; background-color: #0a0a0f;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #0a0a0f; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background: linear-gradient(135deg, #1a1a24 0%, #15151e 100%); border-radius: 16px; border: 1px solid rgba(0, 224, 198, 0.2);">
                    <tr>
                        <td style="padding: 40px; text-align: center;">
                            <h1 style="color: #00E0C6; font-size: 28px; margin: 0;">LabelOS</h1>
                            <h2 style="color: #ffffff; font-size: 24px; margin: 20px 0;">
                                Bienvenue {user_name}! 🎵
                            </h2>
                            <p style="color: rgba(255,255,255,0.8); font-size: 16px; line-height: 1.6;">
                                Votre compte a été créé avec succès.<br>
                                Vous faites maintenant partie de <strong style="color: #00E0C6;">{workspace_name}</strong>.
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
        
        return await EmailService.send_email(
            to_email=to_email,
            subject=f"Bienvenue sur LabelOS - {workspace_name}",
            html_content=html_content
        )
    
    @staticmethod
    async def send_password_reset_email(
        to_email: str,
        reset_link: str
    ) -> dict:
        """Send password reset email"""
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif; background-color: #0a0a0f;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #0a0a0f; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background: linear-gradient(135deg, #1a1a24 0%, #15151e 100%); border-radius: 16px; border: 1px solid rgba(0, 224, 198, 0.2);">
                    <tr>
                        <td style="padding: 40px; text-align: center;">
                            <h1 style="color: #00E0C6; font-size: 28px; margin: 0;">LabelOS</h1>
                            <h2 style="color: #ffffff; font-size: 24px; margin: 20px 0;">
                                Réinitialisation du mot de passe
                            </h2>
                            <p style="color: rgba(255,255,255,0.8); font-size: 16px; line-height: 1.6; margin-bottom: 30px;">
                                Vous avez demandé la réinitialisation de votre mot de passe.<br>
                                Cliquez sur le bouton ci-dessous pour créer un nouveau mot de passe.
                            </p>
                            <a href="{reset_link}" style="display: inline-block; background: linear-gradient(135deg, #00E0C6, #00B4A0); color: #0a0a0f; text-decoration: none; padding: 16px 40px; border-radius: 8px; font-weight: 600; font-size: 16px;">
                                Réinitialiser le mot de passe
                            </a>
                            <p style="color: rgba(255,255,255,0.5); font-size: 12px; margin-top: 30px;">
                                Ce lien expire dans 1 heure.<br>
                                Si vous n'avez pas fait cette demande, ignorez cet email.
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
        
        return await EmailService.send_email(
            to_email=to_email,
            subject="Réinitialisation de votre mot de passe LabelOS",
            html_content=html_content
        )
    
    @staticmethod
    async def send_task_notification_email(
        to_email: str,
        task_title: str,
        assigned_by: str,
        workspace_name: str,
        due_date: Optional[str] = None,
        task_link: Optional[str] = None
    ) -> dict:
        """Send notification when task is assigned"""
        
        due_info = f"<br>📅 Échéance: <strong>{due_date}</strong>" if due_date else ""
        
        html_content = f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial, sans-serif; background-color: #0a0a0f;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #0a0a0f; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background: linear-gradient(135deg, #1a1a24 0%, #15151e 100%); border-radius: 16px; border: 1px solid rgba(0, 224, 198, 0.2);">
                    <tr>
                        <td style="padding: 40px;">
                            <h1 style="color: #00E0C6; font-size: 24px; margin: 0 0 20px 0;">📋 Nouvelle tâche assignée</h1>
                            <p style="color: rgba(255,255,255,0.8); font-size: 16px; line-height: 1.6;">
                                <strong style="color: #00E0C6;">{assigned_by}</strong> vous a assigné une nouvelle tâche 
                                dans <strong>{workspace_name}</strong>:
                            </p>
                            <div style="background: rgba(0,224,198,0.1); border-left: 4px solid #00E0C6; padding: 16px; margin: 20px 0; border-radius: 0 8px 8px 0;">
                                <p style="color: #ffffff; font-size: 18px; font-weight: 600; margin: 0;">
                                    {task_title}
                                </p>
                                <p style="color: rgba(255,255,255,0.6); font-size: 14px; margin: 8px 0 0 0;">
                                    {due_info}
                                </p>
                            </div>
                            {f'<a href="{task_link}" style="display: inline-block; background: linear-gradient(135deg, #00E0C6, #00B4A0); color: #0a0a0f; text-decoration: none; padding: 12px 24px; border-radius: 8px; font-weight: 600;">Voir la tâche</a>' if task_link else ''}
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""
        
        return await EmailService.send_email(
            to_email=to_email,
            subject=f"[LabelOS] Nouvelle tâche: {task_title}",
            html_content=html_content
        )


# Singleton instance
email_service = EmailService()
