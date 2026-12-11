import logging
import smtplib
from email.mime.text import MIMEText
import os
import logging

logger = logging.getLogger("bank_etl")

def send_failure_alert(message):
   
    #Send a failure alert message to the user. 
    EMAIL_PASWORD = os.getenv("EMAIL_PASSWORD")
    EMAIL_ADDRESS = os.getenv("EMAIL_ADDRESS")
    SMTP_SERVER = os.getenv("SMTP_SERVER")

    #send up email body

    FROM = EMAIL_ADDRESS
    TO = EMAIL_ADDRESS  # You can change this to the recipient's email address
    SUBJECT = "ETL Process Failure Alert"   
    MESSAGE = message

    msg = MIMEText(MESSAGE)
    msg['Subject'] = SUBJECT    

    #senging message using SMTP server
    try:
        with smtplib.SMTP(SMTP_SERVER, 587) as server:
            server.starttls()
            server.login(FROM, EMAIL_PASWORD)
            server.sendmail(FROM, TO, msg.as_string())
            logging.info("Failure alert email sent successfully.")
    except Exception as e:
        logging.error(f"Failed to send failure alert email: {e}")   

    
   
    # For demonstration purposes, we'll just print the message.
    # In a real-world scenario, you might send an email or a notification.
    logging.info(f"ALERT: {message}")