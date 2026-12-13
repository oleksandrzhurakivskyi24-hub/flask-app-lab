"""Best-effort SMTP notifications configured through environment variables."""
import os
import smtplib
from email.message import EmailMessage

from flask import current_app


def notify_user(user, subject, body):
    if not user or not user.email_notifications:
        return
    host = os.environ.get("MAIL_SERVER")
    sender = os.environ.get("MAIL_DEFAULT_SENDER")
    if not host or not sender:
        current_app.logger.info("Email notification skipped: SMTP is not configured")
        return
    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = sender
    message["To"] = user.email
    message.set_content(body)
    try:
        port = int(os.environ.get("MAIL_PORT", "587"))
        with smtplib.SMTP(host, port, timeout=10) as smtp:
            smtp.starttls()
            username = os.environ.get("MAIL_USERNAME")
            password = os.environ.get("MAIL_PASSWORD")
            if username:
                smtp.login(username, password or "")
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException):
        current_app.logger.exception("Could not send social notification to %s", user.email)
