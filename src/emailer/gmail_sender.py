"""
Email sender using Gmail SMTP.
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Optional


class GmailSender:
    """Sends emails via Gmail SMTP."""
    
    SMTP_SERVER = "smtp.gmail.com"
    SMTP_PORT = 587
    
    def __init__(self, gmail_address: str, app_password: str):
        """
        Initialize the Gmail sender.
        
        Args:
            gmail_address: Your Gmail address
            app_password: Gmail app password (NOT your regular password)
        """
        self.gmail_address = gmail_address
        self.app_password = app_password
    
    def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        plain_text: Optional[str] = None
    ) -> bool:
        """
        Send an HTML email.
        
        Args:
            to_email: Recipient email address
            subject: Email subject
            html_content: HTML body of the email
            plain_text: Optional plain text fallback
            
        Returns:
            True if sent successfully, False otherwise
        """
        try:
            # Create message
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"Research Reviewer <{self.gmail_address}>"
            msg["To"] = to_email
            
            # Add plain text version (fallback)
            if plain_text:
                msg.attach(MIMEText(plain_text, "plain"))
            
            # Add HTML version
            msg.attach(MIMEText(html_content, "html"))
            
            # Send via SMTP
            with smtplib.SMTP(self.SMTP_SERVER, self.SMTP_PORT) as server:
                server.starttls()
                server.login(self.gmail_address, self.app_password)
                server.send_message(msg)
            
            print(f"[Email] Successfully sent to {to_email}")
            return True
            
        except Exception as e:
            print(f"[Email] Error sending email: {e}")
            return False
