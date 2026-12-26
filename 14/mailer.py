# Sends the verification code. Mailpit catches the e-mail on this computer, so nothing really goes out
import smtplib
from email.message import EmailMessage


def send_code(email, code):
    """Returns False if Mailpit is not running."""
    message = EmailMessage()
    message["Subject"] = "رمز التحقق - مستشفى الياسمين"
    message["From"] = "bot@yasmin.example"
    message["To"] = email
    message.set_content(f"رمز التحقق الخاص بك هو: {code}\nالرمز صالح لمدة 10 دقائق.\n")
    try:
        with smtplib.SMTP("127.0.0.1", 1025, timeout=5) as mailpit:
            mailpit.send_message(message)
        return True
    except OSError:
        return False
