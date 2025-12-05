"""
Public Booking Routes - Müşteri randevu alma rotaları
"""
from flask import render_template, request, redirect, url_for, flash, jsonify, abort
from app.main import main_bp
from app.models import User, Service, Appointment, Customer, Availability, db
from datetime import datetime, timedelta, date, time
        # EMAIL DEVRE DISI
        # # from app.utils.email import send_appointment_confirmation_email, send_new_appointment_alert_email
from sqlalchemy import and_, or_


@main_bp.route('/<slug>')
def booking_profile(slug):
    """İşletme profil sayfası - Hizmet listesi"""
    # Slug'a göre kullanıcıyı bul
    user = User.query.filter_by(slug=slug, is_active=True).first()
    if not user:
        abort(404)
    
    # Aktif ve public hizmetleri getir
    services = Service.query.filter_by(
        user_id=user.id,
        is_active=True,
        is_public=True
    ).order_by(Service.sort_order, Service.name).all()
    
    return render_template('booking/profile.html', 
                         business=user, 
                         services=services)


@main_bp.route('/<slug>/book/<int:service_id>')
def booking_form(slug, service_id):
    """Randevu formu - Tarih ve saat seçimi"""
    # İşletmeyi bul
    user = User.query.filter_by(slug=slug, is_active=True).first()
    if not user:
        abort(404)
    
    # Hizmeti bul
    service = Service.query.filter_by(
        id=service_id,
        user_id=user.id,
        is_active=True,
        is_public=True
    ).first()
    if not service:
        abort(404)
    
    return render_template('booking/booking_form.html',
                         business=user,
                         service=service)


@main_bp.route('/<slug>/book/<int:service_id>/available-slots')
def get_available_slots(slug, service_id):
    """Seçilen tarih için müsait saatleri JSON olarak döndür"""
    # İşletmeyi bul
    user = User.query.filter_by(slug=slug, is_active=True).first()
    if not user:
        return jsonify({'error': 'İşletme bulunamadı'}), 404
    
    # Hizmeti bul
    service = Service.query.filter_by(
        id=service_id,
        user_id=user.id,
        is_active=True
    ).first()
    if not service:
        return jsonify({'error': 'Hizmet bulunamadı'}), 404
    
    # Tarih parametresini al
    date_str = request.args.get('date')
    if not date_str:
        return jsonify({'error': 'Tarih parametresi eksik'}), 400
    
    try:
        selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'Geçersiz tarih formatı'}), 400
    
    # Geçmiş tarih kontrolü
    if selected_date < date.today():
        return jsonify({'slots': []})
    
    # Haftanın gününü bul (0=Pazartesi, 6=Pazar)
    day_of_week = selected_date.weekday()
    
    # O gün için çalışma saatlerini bul
    availability = Availability.query.filter_by(
        user_id=user.id,
        day_of_week=day_of_week,
        is_active=True
    ).first()
    
    if not availability:
        return jsonify({'slots': []})
    
    # Çalışma saatlerini parse et
    work_start = availability.start_time
    work_end = availability.end_time
    
    # Hizmet süresi (dakika)
    service_duration = service.duration
    
    # O gün için mevcut randevuları al
    day_start = datetime.combine(selected_date, time.min)
    day_end = datetime.combine(selected_date, time.max)
    
    existing_appointments = Appointment.query.filter(
        and_(
            Appointment.user_id == user.id,
            Appointment.start_time >= day_start,
            Appointment.start_time <= day_end,
            Appointment.status.in_(['pending', 'confirmed'])
        )
    ).all()
    
    # Müsait slotları hesapla
    available_slots = []
    # work_start ve work_end zaten time objesi
    if isinstance(work_start, str):
        work_start = datetime.strptime(work_start, '%H:%M:%S').time()
    if isinstance(work_end, str):
        work_end = datetime.strptime(work_end, '%H:%M:%S').time()
    
    current_time = datetime.combine(selected_date, work_start)
    end_time = datetime.combine(selected_date, work_end)
    
    # Bugün ise, geçmiş saatleri atlı
    now = datetime.now()
    if selected_date == date.today():
        # En az 1 saat sonrası için randevu
        min_time = now + timedelta(hours=1)
        if current_time < min_time:
            current_time = min_time
            # 30 dakikalık slotlara yuvarla
            if current_time.minute < 30:
                current_time = current_time.replace(minute=30, second=0, microsecond=0)
            else:
                current_time = current_time.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    
    while current_time + timedelta(minutes=service_duration) <= end_time:
        slot_end = current_time + timedelta(minutes=service_duration)
        
        # Bu slot dolu mu kontrol et
        is_available = True
        for apt in existing_appointments:
            apt_start = apt.start_time
            apt_end = apt.end_time
            
            # Çakışma kontrolü
            if (current_time < apt_end and slot_end > apt_start):
                is_available = False
                break
        
        if is_available:
            available_slots.append({
                'time': current_time.strftime('%H:%M'),
                'datetime': current_time.isoformat()
            })
        
        # 30 dakika ilerle
        current_time += timedelta(minutes=30)
    
    return jsonify({'slots': available_slots})


@main_bp.route('/<slug>/book/<int:service_id>', methods=['POST'])
def booking_submit(slug, service_id):
    """Randevu kaydı"""
    # İşletmeyi bul
    user = User.query.filter_by(slug=slug, is_active=True).first()
    if not user:
        flash('İşletme bulunamadı.', 'error')
        return redirect(url_for('main.index'))
    
    # Hizmeti bul
    service = Service.query.filter_by(
        id=service_id,
        user_id=user.id,
        is_active=True,
        is_public=True
    ).first()
    if not service:
        flash('Hizmet bulunamadı.', 'error')
        return redirect(url_for('main.booking_profile', slug=slug))
    
    # Form verilerini al
    full_name = request.form.get('full_name', '').strip()
    phone = request.form.get('phone', '').strip()
    email = request.form.get('email', '').strip()
    appointment_datetime = request.form.get('appointment_datetime')
    notes = request.form.get('notes', '').strip()
    
    # Validasyon
    if not full_name or not phone:
        flash('Lütfen ad soyad ve telefon bilgilerini doldurun.', 'error')
        return redirect(url_for('main.booking_form', slug=slug, service_id=service_id))
    
    if not appointment_datetime:
        flash('Lütfen randevu tarihi ve saati seçin.', 'error')
        return redirect(url_for('main.booking_form', slug=slug, service_id=service_id))
    
    try:
        start_time = datetime.fromisoformat(appointment_datetime)
    except ValueError:
        flash('Geçersiz tarih formatı.', 'error')
        return redirect(url_for('main.booking_form', slug=slug, service_id=service_id))
    
    # Geçmiş tarih kontrolü
    if start_time < datetime.now():
        flash('Geçmiş bir tarih için randevu alamazsınız.', 'error')
        return redirect(url_for('main.booking_form', slug=slug, service_id=service_id))
    
    # Bitiş zamanını hesapla
    end_time = start_time + timedelta(minutes=service.duration)
    
    # Çakışma kontrolü (tekrar)
    conflict = Appointment.query.filter(
        and_(
            Appointment.user_id == user.id,
            Appointment.status.in_(['pending', 'confirmed']),
            or_(
                and_(
                    Appointment.start_time <= start_time,
                    Appointment.end_time > start_time
                ),
                and_(
                    Appointment.start_time < end_time,
                    Appointment.end_time >= end_time
                ),
                and_(
                    Appointment.start_time >= start_time,
                    Appointment.end_time <= end_time
                )
            )
        )
    ).first()
    
    if conflict:
        flash('Seçtiğiniz saat başka bir müşteri tarafından alınmış. Lütfen başka bir saat seçin.', 'error')
        return redirect(url_for('main.booking_form', slug=slug, service_id=service_id))
    
    # Müşteri kaydı kontrol et veya oluştur
    customer = Customer.query.filter_by(
        user_id=user.id,
        phone=phone
    ).first()
    
    if not customer:
        customer = Customer(
            user_id=user.id,
            full_name=full_name,
            phone=phone,
            email=email if email else None,
            is_active=True
        )
        db.session.add(customer)
        db.session.flush()
    else:
        # Müşteri varsa bilgilerini güncelle
        customer.full_name = full_name
        if email:
            customer.email = email
    
    # Randevuyu oluÅŸtur
    # SÄ°MÃŒLE ÖDEME: Otomatik olarak onaylanmÄ±ÅŸ ve Ã¶denmiÅŸ olarak kaydediliyor
    appointment = Appointment(
        user_id=user.id,
        customer_id=customer.id,
        service_id=service.id,
        start_time=start_time,
        end_time=end_time,
        status='confirmed',  # Otomatik onaylandÄ± (simÃ¼lasyon)
        payment_status='paid',  # Ödeme tamamlandÄ± (simÃ¼lasyon)
        total_price=service.price,
        paid_amount=service.price,  # Tam Ã¶deme yapÄ±ldÄ±
        customer_note=notes if notes else None
    )
    
    # Depozito hesapla
    if service.requires_deposit:
        if service.deposit_percentage:
            appointment.deposit_amount = (service.price * service.deposit_percentage) / 100
        elif service.deposit_amount:
            appointment.deposit_amount = service.deposit_amount
    
    db.session.add(appointment)
    
    # Müşteri istatistiklerini güncelle
    customer.total_appointments = (customer.total_appointments or 0) + 1
    customer.last_visit = start_time
    
    try:
        db.session.commit()

        #  EMAIL BİLDİRİMLERİ
        try:
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            today_end = today_start + timedelta(days=1)
            
            stats = {
                'today_appointments': Appointment.query.filter(
                    Appointment.user_id == user.id,
                    Appointment.start_time >= today_start,
                    Appointment.start_time < today_end
                ).count(),
                'pending_appointments': Appointment.query.filter(
                    Appointment.user_id == user.id,
                    Appointment.status == 'pending'
                ).count()
            }
            
        # EMAIL DEVRE DISI
        #             send_appointment_confirmation_email(appointment, customer, service, user)
            send_new_appointment_alert_email(appointment, customer, service, user, stats)
        except Exception as email_error:
            print(f'Email error: {email_error}')
        
        return redirect(url_for('main.booking_success', 
                              slug=slug, 
                              appointment_id=appointment.id))
    except Exception as e:
        db.session.rollback()
        flash('Randevu kaydedilirken bir hata oluştu. Lütfen tekrar deneyin.', 'error')
        return redirect(url_for('main.booking_form', slug=slug, service_id=service_id))


@main_bp.route('/<slug>/success/<int:appointment_id>')
def booking_success(slug, appointment_id):
    """Randevu başarı sayfası"""
    # İşletmeyi bul
    user = User.query.filter_by(slug=slug, is_active=True).first()
    if not user:
        abort(404)
    
    # Randevuyu bul
    appointment = Appointment.query.filter_by(
        id=appointment_id,
        user_id=user.id
    ).first()
    if not appointment:
        abort(404)
    
    return render_template('booking/success.html',
                         business=user,
                         appointment=appointment)
