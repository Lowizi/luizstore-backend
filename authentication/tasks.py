"""
Celery tasks for authentication app (moved from accounts).
"""

from celery import shared_task
from celery.utils.log import get_task_logger
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.html import strip_tags

User = get_user_model()
logger = get_task_logger(__name__)


def get_from_email():
    """Get the from email address."""
    return getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@luizstores.com")


@shared_task
def send_verification_email(user_id: int, otp: str):
    try:
        user = User.objects.get(id=user_id)

        logger.info(f"[OTP] {otp}")
        logger.info(
            f"[OTP] User: {user.email} | OTP: {otp} | Expires in: {settings.OTP_EXPIRE_MINUTES} min"
        )

        subject = "Verify Your Email - LuizStores"

        context = {
            "user_name": user.get_short_name(),
            "user_email": user.email,
            "otp_code": otp,
            "otp_expire_minutes": settings.OTP_EXPIRE_MINUTES,
        }

        html_content = render_to_string("email/verification.html", context)
        text_content = strip_tags(html_content)

        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=get_from_email(),
            to=[user.email],
        )
        email.attach_alternative(html_content, "text/html")
        email.send(fail_silently=False)

        logger.info(f"[EMAIL] Verification email sent to {user.email}")
        return f"Verification email sent to {user.email}"

    except User.DoesNotExist:
        logger.error(f"[EMAIL] User {user_id} not found")
        return f"User {user_id} not found"
    except Exception as e:
        logger.error(f"[EMAIL] Failed to send verification email: {str(e)}")
        return f"Failed to send email: {str(e)}"


@shared_task
def send_welcome_email(user_id: int):
    try:
        user = User.objects.get(id=user_id)

        subject = "Welcome to LuizStores!"

        context = {
            "user_name": user.get_short_name(),
            "user_email": user.email,
            "user_role": getattr(user, "role", "buyer"),
        }

        html_content = render_to_string("email/welcome.html", context)
        text_content = strip_tags(html_content)

        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=get_from_email(),
            to=[user.email],
        )
        email.attach_alternative(html_content, "text/html")
        email.send(fail_silently=False)

        logger.info(f"[EMAIL] Welcome email sent to {user.email}")
        return f"Welcome email sent to {user.email}"

    except User.DoesNotExist:
        logger.error(f"[EMAIL] User {user_id} not found")
        return f"User {user_id} not found"
    except Exception as e:
        logger.error(f"[EMAIL] Failed to send welcome email: {str(e)}")
        return f"Failed to send email: {str(e)}"


@shared_task
def send_password_reset_email(user_id: int, reset_token: str):
    try:
        user = User.objects.get(id=user_id)

        reset_url = f"https://luizstores.vercel.app/reset-password?token={reset_token}"

        subject = "Reset Your Password - LuizStores"

        context = {
            "user_name": user.get_short_name(),
            "user_email": user.email,
            "reset_url": reset_url,
        }

        html_content = render_to_string("email/password_reset.html", context)
        text_content = strip_tags(html_content)

        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=get_from_email(),
            to=[user.email],
        )
        email.attach_alternative(html_content, "text/html")
        email.send(fail_silently=False)

        logger.info(f"[EMAIL] Password reset email sent to {user.email}")
        return f"Password reset email sent to {user.email}"

    except User.DoesNotExist:
        logger.error(f"[EMAIL] User {user_id} not found")
        return f"User {user_id} not found"
    except Exception as e:
        logger.error(f"[EMAIL] Failed to send password reset email: {str(e)}")
        return f"Failed to send email: {str(e)}"


@shared_task
def send_password_change_otp(user_id: int, otp: str):
    try:
        user = User.objects.get(id=user_id)

        logger.info(f"[PASSWORD-OTP] {otp}")

        subject = "Verify Password Change - LuizStores"

        context = {
            "user_name": user.get_short_name(),
            "user_email": user.email,
            "otp_code": otp,
            "otp_expire_minutes": settings.OTP_EXPIRE_MINUTES,
        }

        html_content = render_to_string("email/password_change_otp.html", context)
        text_content = strip_tags(html_content)

        email = EmailMultiAlternatives(
            subject=subject,
            body=text_content,
            from_email=get_from_email(),
            to=[user.email],
        )
        email.attach_alternative(html_content, "text/html")
        email.send(fail_silently=False)

        logger.info(f"[EMAIL] Password change OTP sent to {user.email}")
        return f"Password change OTP sent to {user.email}"
    except User.DoesNotExist:
        logger.error(f"[EMAIL] User {user_id} not found")
        return f"User {user_id} not found"
    except Exception as e:
        logger.error(f"[EMAIL] Failed to send password change OTP: {str(e)}")
        return f"Failed to send email: {str(e)}"
