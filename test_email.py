from app import create_app
from flask_mail import Message
from app import mail

app = create_app()
with app.app_context():
    print("EMAIL CONFIG:")
    print(f"  Server: {app.config.get('MAIL_SERVER')}")
    print(f"  Port: {app.config.get('MAIL_PORT')}")
    print(f"  Username: {app.config.get('MAIL_USERNAME')}")
    print(f"  TLS: {app.config.get('MAIL_USE_TLS')}")
    
    msg = Message(
        subject='Test Email',
        recipients=['ozanerdem1903@gmail.com'],
        body='This is a test email'
    )
    
    print("\nSending test email...")
    try:
        mail.send(msg)
        print("SUCCESS - Email sent!")
    except Exception as e:
        print(f"ERROR: {e}")
        import traceback
        traceback.print_exc()
