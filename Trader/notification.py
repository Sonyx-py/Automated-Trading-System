import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


def send_custom_email(subject:str, body:str):
    '''
        Since we know who we are sending the mail to and we also know the smtp data, we just pass the subject and body
    '''
    recipient_email = os.getenv('IQ_EMAIL')
    sender_email = os.getenv('SMTP_EMAIL')
    password = os.getenv('SMTP_PASSWORD')

    smtp_port = 587
    smtp_server = "smtp.gmail.com"
    try:
        # Create the email message
        msg = MIMEMultipart()
        msg["From"] = sender_email
        msg["To"] = recipient_email
        msg["Subject"] = subject

        # Attach the body text
        msg.attach(MIMEText(body, "plain"))

        # Connect to the SMTP server
        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()  # Secure the connection
            server.login(sender_email, password)
            server.sendmail(sender_email, recipient_email, msg.as_string())


    except Exception as e:
        print(f"Error: {e}")