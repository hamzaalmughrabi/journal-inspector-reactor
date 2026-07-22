import os
import smtplib
from email.message import EmailMessage

def send_email_notification(subject: str, message: str):
    smtp_server = os.getenv("SMTP_SERVER")
    smtp_port = os.getenv("SMTP_PORT")
    smtp_user = os.getenv("SMTP_USERNAME")
    smtp_pass = os.getenv("SMTP_PASSWORD")
    sender_email = os.getenv("SMTP_FROM_EMAIL")
    recipient_email = os.getenv("NOTIFICATION_EMAIL")

    if not all([smtp_server, smtp_port, smtp_user, smtp_pass, sender_email, recipient_email]):
        print("Email notifications are not fully configured in .env. Skipping.")
        return

    try:
        msg = EmailMessage()
        msg.set_content(message)
        msg["Subject"] = subject
        msg["From"] = sender_email
        msg["To"] = recipient_email

        if str(smtp_port) == "465":
            with smtplib.SMTP_SSL(smtp_server, int(smtp_port)) as server:
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        else:
            with smtplib.SMTP(smtp_server, int(smtp_port)) as server:
                server.starttls()
                server.login(smtp_user, smtp_pass)
                server.send_message(msg)
        print(f"Notification email sent: {subject}")
    except Exception as e:
        print(f"Failed to send email notification: {e}")
