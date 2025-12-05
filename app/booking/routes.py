"""
Booking Routes - Online randevu alma rotaları
"""
from flask import render_template, redirect, url_for, flash, request, jsonify
from datetime import datetime, timedelta
from app.booking import booking_bp
from app.models import db, User, Service, Customer, Appointment


@booking_bp.route('/<int:user_id>')
def select_service(user_id):
    """
    Randevu alma - Adım 1: Hizmet seçimi
    Kullanıcının public booking sayfası
    """
    provider = User.query.get_or_404(user_id)
    
    if not provider.is_active:
        flash('Bu işletme şu anda aktif değil.', 'warning')
        return redirect(url_for('main.index'))
    
    services = Service.query.filter_by(
        user_id=user_id,
        is_active=True,
        is_public=True
    ).order_by(Service.sort_order, Service.name).all()
    
    return render_template('booking/select_service.html',
                         provider=provider,
                         services=services)


@booking_bp.route('/<int:user_id>/service/<int:service_id>')
def select_datetime(user_id, service_id):
    """
    Randevu alma - Adım 2: Tarih ve saat seçimi
    """
    provider = User.query.get_or_404(user_id)
    service = Service.query.get_or_404(service_id)
    
    if service.user_id != user_id or not service.is_public or not service.is_active:
        flash('Geçersiz hizmet seçimi.', 'danger')
        return redirect(url_for('booking.select_service', user_id=user_id))
    
    return render_template('booking/select_datetime.html',
                         provider=provider,
                         service=service)


@booking_bp.route('/<int:user_id>/service/<int:service_id>/confirm', methods=['GET', 'POST'])
def confirm_booking(user_id, service_id):
    """
    Randevu alma - Adım 3: Bilgileri onaylama ve müşteri bilgileri
    """
    provider = User.query.get_or_404(user_id)
    service = Service.query.get_or_404(service_id)
    
    # URL'den tarih/saat bilgisini al
    selected_datetime = request.args.get('datetime')
    if not selected_datetime:
        flash('Lütfen tarih ve saat seçin.', 'warning')
        return redirect(url_for('booking.select_datetime', user_id=user_id, service_id=service_id))
    
    start_time = datetime.fromisoformat(selected_datetime)
    end_time = start_time + timedelta(minutes=service.duration)
    
    if request.method == 'POST':
        # Müşteri bilgilerini al
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        email = request.form.get('email')
        customer_note = request.form.get('customer_note', '')
        
        # Müşteriyi bul veya oluştur
        customer = Customer.query.filter_by(
            user_id=user_id,
            phone=phone
        ).first()
        
        if not customer:
            customer = Customer(
                user_id=user_id,
                full_name=full_name,
                phone=phone,
                email=email
            )
            db.session.add(customer)
            db.session.flush()
        
        # Randevuyu oluştur
        appointment = Appointment(
            user_id=user_id,
            customer_id=customer.id,
            service_id=service.id,
            start_time=start_time,
            end_time=end_time,
            total_price=service.price,
            deposit_amount=service.get_deposit_amount(),
            customer_note=customer_note,
            status='pending'
        )
        
        db.session.add(appointment)
        db.session.commit()
        
        flash('Randevunuz başarıyla oluşturuldu! En kısa sürede onay verilecektir.', 'success')
        return redirect(url_for('booking.success', appointment_id=appointment.id))
    
    return render_template('booking/confirm.html',
                         provider=provider,
                         service=service,
                         start_time=start_time,
                         end_time=end_time)


@booking_bp.route('/success/<int:appointment_id>')
def success(appointment_id):
    """Randevu başarı sayfası"""
    appointment = Appointment.query.get_or_404(appointment_id)
    return render_template('booking/success.html', appointment=appointment)


@booking_bp.route('/api/<int:user_id>/available-slots')
def api_available_slots(user_id):
    """
    Müsait randevu saatleri API'si
    Query params: date (YYYY-MM-DD), service_id
    """
    date_str = request.args.get('date')
    service_id = request.args.get('service_id', type=int)
    
    if not date_str or not service_id:
        return jsonify({'error': 'date ve service_id gerekli'}), 400
    
    service = Service.query.get_or_404(service_id)
    selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    
    # Çalışma saatleri (config'den veya user settings'den)
    start_hour = 9
    end_hour = 18
    
    # O gün için dolu saatleri bul
    day_start = datetime.combine(selected_date, datetime.min.time())
    day_end = datetime.combine(selected_date, datetime.max.time())
    
    booked_appointments = Appointment.query.filter(
        Appointment.user_id == user_id,
        Appointment.start_time >= day_start,
        Appointment.start_time <= day_end,
        Appointment.status.in_(['pending', 'confirmed'])
    ).all()
    
    # Müsait saatleri hesapla
    available_slots = []
    current_time = datetime.combine(selected_date, datetime.min.time().replace(hour=start_hour))
    end_time = datetime.combine(selected_date, datetime.min.time().replace(hour=end_hour))
    
    while current_time < end_time:
        slot_end = current_time + timedelta(minutes=service.duration)
        
        # Bu slot dolu mu?
        is_available = True
        for apt in booked_appointments:
            if not (slot_end <= apt.start_time or current_time >= apt.end_time):
                is_available = False
                break
        
        if is_available:
            available_slots.append({
                'time': current_time.strftime('%H:%M'),
                'datetime': current_time.isoformat()
            })
        
        current_time += timedelta(minutes=30)  # 30 dakika aralıklar
    
    return jsonify(available_slots)
