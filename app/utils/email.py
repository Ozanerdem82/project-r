"""
Email Utility Functions
"""
from flask import render_template, current_app
from flask_mail import Message
from threading import Thread
from app import mail


def send_async_email(app, msg):
    with app.app_context():
        try:
            print(f"EMAIL SEND START: {msg.subject} to {msg.recipients}")
            mail.send(msg)
            print(f"EMAIL SENT OK")
        except Exception as e:
            print(f"EMAIL ERROR: {str(e)}")
            print(f"SMTP: {current_app.config.get('MAIL_SERVER')}:{current_app.config.get('MAIL_PORT')}")
            print(f"USER: {current_app.config.get('MAIL_USERNAME')}")
            import traceback
            traceback.print_exc()


def send_email(subject, recipients, html_body, text_body=None):
    msg = Message(
        subject=subject,
        recipients=recipients,
        html=html_body,
        body=text_body or 'Please view in HTML'
    )
    
    app = current_app._get_current_object()
    thread = Thread(target=send_async_email, args=(app, msg))
    thread.start()
    
    return thread


def send_appointment_confirmation_email(appointment, customer, service, business_user):
    if not customer.email:
        print('CUSTOMER EMAIL MISSING - SKIPPED')
        return None
    
    html_body = render_template(
        'email/appointment_confirmed.html',
        customer_name=customer.full_name,
        business_name=business_user.business_name or business_user.full_name,
        appointment_date=appointment.start_time.strftime('%d.%m.%Y'),
        appointment_time=appointment.start_time.strftime('%H:%M'),
        duration=service.duration,
        service_name=service.name,
        price=f'{service.price:,.2f}',
        customer_note=appointment.customer_note,
        business_phone=business_user.phone,
        business_email=business_user.email,
        business_address=None
    )
    
    subject = f'Randevu Onayi - {business_user.business_name or business_user.full_name}'
    
    return send_email(
        subject=subject,
        recipients=[customer.email],
        html_body=html_body
    )


def send_new_appointment_alert_email(appointment, customer, service, business_user, stats):
    if not business_user.email:
        print('BUSINESS EMAIL MISSING - SKIPPED')
        return None
    
    dashboard_url = current_app.config.get('BASE_URL', 'http://127.0.0.1:5000') + '/dashboard/appointments'
    
    html_body = render_template(
        'email/new_appointment_alert.html',
        customer_name=customer.full_name,
        customer_phone=customer.phone,
        customer_email=customer.email or 'Belirtilmedi',
        appointment_date=appointment.start_time.strftime('%d.%m.%Y'),
        appointment_time=appointment.start_time.strftime('%H:%M'),
        duration=service.duration,
        service_name=service.name,
        price=f'{service.price:,.2f}',
        customer_note=appointment.customer_note,
        dashboard_url=dashboard_url,
        today_appointments=stats.get('today_appointments', 0),
        pending_appointments=stats.get('pending_appointments', 0)
    )
    
    subject = f'Yeni Randevu - {customer.full_name}'
    
    return send_email(
        subject=subject,
        recipients=[business_user.email],
        html_body=html_body
    )


def send_appointment_reminder_email(appointment, customer, service, business_user):
    pass


def send_appointment_cancellation_email(appointment, customer, service, business_user):
    pass
