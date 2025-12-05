"""
Email Utility Functions
Randevu ve bildirim email'lerinin gÃ¶nderilmesi
"""
from flask import render_template, current_app
from flask_mail import Message
from threading import Thread
from app import mail


def send_async_email(app, msg):
    """
    Asenkron email gÃ¶nderimi
    Thread ile Ã§alÄ±ÅŸÄ±r, ana thread'i bloklamaz
    """
    with app.app_context():
        try:
            mail.send(msg)
        except Exception as e:
            current_app.logger.error(f'Email gÃ¶nderimi baÅŸarÄ±sÄ±z: {str(e)}')


def send_email(subject, recipients, html_body, text_body=None):
    """
    Email gÃ¶nderme ana fonksiyonu
    
    Args:
        subject: Email konusu
        recipients: AlÄ±cÄ± email adresleri (list)
        html_body: HTML email iÃ§eriÄŸi
        text_body: Plain text iÃ§erik (opsiyonel)
    """
    msg = Message(
        subject=subject,
        recipients=recipients,
        html=html_body,
        body=text_body or 'LÃ¼tfen bu emaili HTML gÃ¶rÃ¼nÃ¼mÃ¼nde aÃ§Ä±nÄ±z.'
    )
    
    # Asenkron gÃ¶nder
    app = current_app._get_current_object()
    thread = Thread(target=send_async_email, args=(app, msg))
    thread.start()
    
    return thread


def send_appointment_confirmation_email(appointment, customer, service, business_user):
    """
    MÃ¼ÅŸteriye randevu onay email'i gÃ¶nder
    
    Args:
        appointment: Appointment model instance
        customer: Customer model instance
        service: Service model instance
        business_user: User model instance (iÅŸletme sahibi)
    """
    # MÃ¼ÅŸterinin email adresi yoksa gÃ¶nderme
    if not customer.email:
        return None
    
    # Template'i render et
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
        business_address=None  # Ä°leride eklenebilir
    )
    
    subject = f'âœ“ Randevu OnayÄ± - {business_user.business_name or business_user.full_name}'
    
    return send_email(
        subject=subject,
        recipients=[customer.email],
        html_body=html_body
    )


def send_new_appointment_alert_email(appointment, customer, service, business_user, stats):
    """
    Ä°ÅŸletme sahibine yeni randevu bildirimi gÃ¶nder
    
    Args:
        appointment: Appointment model instance
        customer: Customer model instance
        service: Service model instance
        business_user: User model instance (iÅŸletme sahibi)
        stats: Dashboard istatistikleri dict
    """
    # Dashboard URL'i oluÅŸtur
    dashboard_url = current_app.config.get('SERVER_URL', 'http://127.0.0.1:5000') + '/dashboard'
    
    # Template'i render et
    html_body = render_template(
        'email/new_appointment_alert.html',
        customer_name=customer.full_name,
        customer_phone=customer.phone,
        customer_email=customer.email,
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
    
    subject = f'ğŸ”” Yeni Randevu - {customer.full_name}'
    
    return send_email(
        subject=subject,
        recipients=[business_user.email],
        html_body=html_body
    )


def send_appointment_reminder_email(appointment, customer, service, business_user):
    """
    Randevu hatÄ±rlatma email'i gÃ¶nder (Ä°leride kullanÄ±lmak Ã¼zere)
    
    Args:
        appointment: Appointment model instance
        customer: Customer model instance
        service: Service model instance
        business_user: User model instance
    """
    # TODO: HatÄ±rlatma template'i oluÅŸturulacak
    pass


def send_appointment_cancellation_email(appointment, customer, service, business_user, reason=None):
    """
    Randevu iptal bildirimi email'i gÃ¶nder (Ä°leride kullanÄ±lmak Ã¼zere)
    
    Args:
        appointment: Appointment model instance
        customer: Customer model instance
        service: Service model instance
        business_user: User model instance
        reason: Ä°ptal sebebi (opsiyonel)
    """
    # TODO: Ä°ptal template'i oluÅŸturulacak
    pass

