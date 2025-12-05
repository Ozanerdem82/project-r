"""
Dashboard Routes - Yönetim paneli rotaları
"""
from flask import render_template, redirect, url_for, flash, request, jsonify, current_app
from flask_login import login_required, current_user
from datetime import datetime, timedelta, time
from sqlalchemy import func
from werkzeug.utils import secure_filename
import os
from app.dashboard import dashboard_bp
from app.models import db, Customer, Service, Appointment, Availability, User


@dashboard_bp.route('/')
@login_required
def index():
    """Dashboard ana sayfa - İstatistikler ve özet bilgiler"""
    
    # Bugünkü randevular
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    today_appointments = Appointment.query.filter(
        Appointment.user_id == current_user.id,
        Appointment.start_time >= today_start,
        Appointment.start_time <= today_end
    ).order_by(Appointment.start_time).all()
    
    # Bu haftanın istatistikleri
    week_start = today_start - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=7)
    
    week_stats = db.session.query(
        func.count(Appointment.id).label('total'),
        func.sum(Appointment.total_price).label('revenue')
    ).filter(
        Appointment.user_id == current_user.id,
        Appointment.start_time >= week_start,
        Appointment.start_time < week_end,
        Appointment.status.in_(['confirmed', 'completed'])
    ).first()
    
    # Bu ayın istatistikleri
    month_start = today_start.replace(day=1)
    if today_start.month == 12:
        month_end = today_start.replace(year=today_start.year + 1, month=1, day=1)
    else:
        month_end = today_start.replace(month=today_start.month + 1, day=1)
    
    month_stats = db.session.query(
        func.sum(Appointment.total_price).label('revenue')
    ).filter(
        Appointment.user_id == current_user.id,
        Appointment.start_time >= month_start,
        Appointment.start_time < month_end,
        Appointment.status.in_(['confirmed', 'completed'])
    ).first()
    
    # Bekleyen onaylar
    pending_count = Appointment.query.filter(
        Appointment.user_id == current_user.id,
        Appointment.status == 'pending'
    ).count()
    
    # Yaklaşan randevular (gelecek 7 gün)
    upcoming_appointments = Appointment.query.filter(
        Appointment.user_id == current_user.id,
        Appointment.start_time > datetime.utcnow(),
        Appointment.start_time <= datetime.utcnow() + timedelta(days=7),
        Appointment.status.in_(['pending', 'confirmed'])
    ).order_by(Appointment.start_time).limit(5).all()
    
    # Toplam istatistikler
    total_customers = Customer.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).count()
    
    total_services = Service.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).count()
    
    stats = {
        'today_appointments': len(today_appointments),
        'week_appointments': week_stats.total or 0,
        'week_revenue': week_stats.revenue or 0,
        'month_revenue': month_stats.revenue or 0,
        'pending_appointments': pending_count,
        'total_customers': total_customers,
        'total_services': total_services
    }
    
    return render_template('dashboard/index.html',
                         stats=stats,
                         today_appointments=today_appointments,
                         upcoming_appointments=upcoming_appointments)


@dashboard_bp.route('/calendar')
@login_required
def calendar():
    """Takvim görünümü"""
    # Bugünkü randevular
    today = datetime.utcnow().date()
    today_start = datetime.combine(today, datetime.min.time())
    today_end = datetime.combine(today, datetime.max.time())
    
    today_count = Appointment.query.filter(
        Appointment.user_id == current_user.id,
        Appointment.start_time >= today_start,
        Appointment.start_time <= today_end
    ).count()
    
    # Bu haftanın randevuları
    week_start = today_start - timedelta(days=today.weekday())
    week_end = week_start + timedelta(days=7)
    
    week_count = Appointment.query.filter(
        Appointment.user_id == current_user.id,
        Appointment.start_time >= week_start,
        Appointment.start_time < week_end
    ).count()
    
    # Bu ayın randevuları
    month_start = datetime(today.year, today.month, 1)
    if today.month == 12:
        month_end = datetime(today.year + 1, 1, 1)
    else:
        month_end = datetime(today.year, today.month + 1, 1)
    
    month_count = Appointment.query.filter(
        Appointment.user_id == current_user.id,
        Appointment.start_time >= month_start,
        Appointment.start_time < month_end
    ).count()
    
    return render_template('dashboard/calendar.html',
                         today_count=today_count,
                         week_count=week_count,
                         month_count=month_count)


@dashboard_bp.route('/appointments')
@login_required
def appointments():
    """Randevu listesi"""
    page = request.args.get('page', 1, type=int)
    status_filter = request.args.get('status', 'all')
    
    query = Appointment.query.filter_by(user_id=current_user.id)
    
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    
    appointments_paginated = query.order_by(
        Appointment.start_time.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('dashboard/appointments.html',
                         appointments=appointments_paginated)


@dashboard_bp.route('/customers')
@login_required
def customers():
    """Müşteri listesi (CRM)"""
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    
    query = Customer.query.filter_by(user_id=current_user.id, is_active=True)
    
    if search:
        query = query.filter(
            db.or_(
                Customer.full_name.ilike(f'%{search}%'),
                Customer.phone.ilike(f'%{search}%'),
                Customer.email.ilike(f'%{search}%')
            )
        )
    
    customers_paginated = query.order_by(
        Customer.created_at.desc()
    ).paginate(page=page, per_page=20, error_out=False)
    
    return render_template('dashboard/customers.html',
                         customers=customers_paginated,
                         search=search)


@dashboard_bp.route('/customers/add', methods=['POST'])
@login_required
def add_customer():
    """Yeni müşteri ekle"""
    try:
        customer = Customer(
            user_id=current_user.id,
            full_name=request.form.get('full_name'),
            phone=request.form.get('phone'),
            email=request.form.get('email', ''),
            birth_date=datetime.strptime(request.form.get('birth_date'), '%Y-%m-%d').date() 
                if request.form.get('birth_date') else None,
            gender=request.form.get('gender', ''),
            address=request.form.get('address', ''),
            city=request.form.get('city', ''),
            notes=request.form.get('notes', ''),
            is_active=True
        )
        
        db.session.add(customer)
        db.session.commit()
        
        flash('Müşteri başarıyla eklendi!', 'success')
        return redirect(url_for('dashboard.customers'))
    except Exception as e:
        db.session.rollback()
        flash(f'Hata: {str(e)}', 'error')
        return redirect(url_for('dashboard.customers'))


@dashboard_bp.route('/customers/edit/<int:id>', methods=['POST'])
@login_required
def edit_customer(id):
    """Müşteri bilgilerini güncelle"""
    customer = Customer.query.filter_by(
        id=id, 
        user_id=current_user.id
    ).first_or_404()
    
    try:
        customer.full_name = request.form.get('full_name')
        customer.phone = request.form.get('phone')
        customer.email = request.form.get('email', '')
        customer.birth_date = datetime.strptime(request.form.get('birth_date'), '%Y-%m-%d').date() \
            if request.form.get('birth_date') else None
        customer.gender = request.form.get('gender', '')
        customer.address = request.form.get('address', '')
        customer.city = request.form.get('city', '')
        customer.notes = request.form.get('notes', '')
        customer.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        flash('Müşteri bilgileri güncellendi!', 'success')
        return redirect(url_for('dashboard.customers'))
    except Exception as e:
        db.session.rollback()
        flash(f'Hata: {str(e)}', 'error')
        return redirect(url_for('dashboard.customers'))


@dashboard_bp.route('/customers/delete/<int:id>', methods=['POST'])
@login_required
def delete_customer(id):
    """Müşteri sil (soft delete)"""
    customer = Customer.query.filter_by(
        id=id,
        user_id=current_user.id
    ).first_or_404()
    
    try:
        # Soft delete
        customer.is_active = False
        customer.updated_at = datetime.utcnow()
        db.session.commit()
        
        flash('Müşteri silindi!', 'success')
        return redirect(url_for('dashboard.customers'))
    except Exception as e:
        db.session.rollback()
        flash(f'Hata: {str(e)}', 'error')
        return redirect(url_for('dashboard.customers'))


@dashboard_bp.route('/services')
@login_required
def services():
    """Hizmet listesi"""
    services = Service.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).order_by(Service.sort_order, Service.name).all()
    
    return render_template('dashboard/services.html', services=services)


@dashboard_bp.route('/services/add', methods=['POST'])
@login_required
def add_service():
    """Yeni hizmet ekle"""
    try:
        service = Service(
            user_id=current_user.id,
            name=request.form.get('name'),
            description=request.form.get('description', ''),
            duration=int(request.form.get('duration', 30)),
            price=float(request.form.get('price', 0)),
            color=request.form.get('color', '#3b82f6'),
            is_online=request.form.get('is_online') == 'true',
            is_public=request.form.get('is_public', 'true') == 'true',
            requires_deposit=request.form.get('requires_deposit') == 'true',
            deposit_amount=float(request.form.get('deposit_amount', 0))
        )
        
        db.session.add(service)
        db.session.commit()
        
        flash('Hizmet başarıyla eklendi!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Hizmet eklenirken hata oluştu: {str(e)}', 'danger')
    
    return redirect(url_for('dashboard.services'))


@dashboard_bp.route('/services/edit/<int:service_id>', methods=['POST'])
@login_required
def edit_service(service_id):
    """Hizmet düzenle"""
    service = Service.query.get_or_404(service_id)
    
    # Yetki kontrolü
    if service.user_id != current_user.id:
        flash('Bu hizmeti düzenleme yetkiniz yok.', 'danger')
        return redirect(url_for('dashboard.services'))
    
    try:
        service.name = request.form.get('name')
        service.description = request.form.get('description', '')
        service.duration = int(request.form.get('duration', 30))
        service.price = float(request.form.get('price', 0))
        service.color = request.form.get('color', '#3b82f6')
        service.is_online = request.form.get('is_online') == 'true'
        service.is_public = request.form.get('is_public', 'true') == 'true'
        service.requires_deposit = request.form.get('requires_deposit') == 'true'
        service.deposit_amount = float(request.form.get('deposit_amount', 0))
        
        db.session.commit()
        flash('Hizmet başarıyla güncellendi!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Hizmet güncellenirken hata oluştu: {str(e)}', 'danger')
    
    return redirect(url_for('dashboard.services'))


@dashboard_bp.route('/services/delete/<int:service_id>', methods=['POST'])
@login_required
def delete_service(service_id):
    """Hizmet sil"""
    service = Service.query.get_or_404(service_id)
    
    # Yetki kontrolü
    if service.user_id != current_user.id:
        flash('Bu hizmeti silme yetkiniz yok.', 'danger')
        return redirect(url_for('dashboard.services'))
    
    try:
        service.is_active = False  # Soft delete
        db.session.commit()
        flash('Hizmet başarıyla silindi!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Hizmet silinirken hata oluştu: {str(e)}', 'danger')
    
    return redirect(url_for('dashboard.services'))


@dashboard_bp.route('/settings')
@login_required
def settings():
    """Ayarlar ana sayfası - Genel ayarlara yönlendir"""
    return redirect(url_for('dashboard.settings_general'))


@dashboard_bp.route('/settings/general', methods=['GET', 'POST'])
@login_required
def settings_general():
    """Genel işletme ayarları"""
    if request.method == 'POST':
        try:
            # Form verilerini al
            current_user.business_name = request.form.get('business_name', '').strip()
            current_user.profession = request.form.get('profession', '').strip()
            current_user.phone = request.form.get('phone', '').strip()
            current_user.about = request.form.get('about', '').strip()
            
            # Slug kontrolü ve güncelleme
            new_slug = request.form.get('slug', '').strip().lower()
            if new_slug:
                # Slug formatını düzenle (sadece harf, rakam ve tire)
                new_slug = ''.join(c if c.isalnum() or c == '-' else '-' for c in new_slug)
                new_slug = '-'.join(filter(None, new_slug.split('-')))  # Çift tireleri temizle
                
                # Slug benzersizliği kontrolü
                if new_slug != current_user.slug:
                    existing = User.query.filter_by(slug=new_slug).first()
                    if existing:
                        flash('Bu URL uzantısı zaten kullanılıyor. Lütfen başka bir tane seçin.', 'error')
                        return redirect(url_for('dashboard.settings_general'))
                    current_user.slug = new_slug
            
            # Logo yükleme
            if 'logo' in request.files:
                logo_file = request.files['logo']
                if logo_file and logo_file.filename:
                    # Dosya güvenliği
                    allowed_extensions = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
                    filename = secure_filename(logo_file.filename)
                    file_ext = filename.rsplit('.', 1)[1].lower() if '.' in filename else ''
                    
                    if file_ext in allowed_extensions:
                        # Uploads klasörünü oluştur
                        upload_folder = os.path.join(current_app.root_path, 'static', 'uploads', 'logos')
                        os.makedirs(upload_folder, exist_ok=True)
                        
                        # Benzersiz dosya adı oluştur
                        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                        new_filename = f"logo_{current_user.id}_{timestamp}.{file_ext}"
                        file_path = os.path.join(upload_folder, new_filename)
                        
                        # Eski logoyu sil
                        if current_user.logo_url:
                            old_logo_path = os.path.join(current_app.root_path, 'static', current_user.logo_url.lstrip('/'))
                            if os.path.exists(old_logo_path):
                                try:
                                    os.remove(old_logo_path)
                                except:
                                    pass
                        
                        # Yeni logoyu kaydet
                        logo_file.save(file_path)
                        current_user.logo_url = f"/uploads/logos/{new_filename}"
                    else:
                        flash('Geçersiz dosya formatı. Sadece PNG, JPG, JPEG, GIF, WEBP desteklenir.', 'error')
                        return redirect(url_for('dashboard.settings_general'))
            
            current_user.updated_at = datetime.utcnow()
            db.session.commit()
            
            flash('İşletme ayarları başarıyla güncellendi!', 'success')
            return redirect(url_for('dashboard.settings_general'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Hata: {str(e)}', 'error')
    
    return render_template('dashboard/settings_general.html')


@dashboard_bp.route('/api/appointments')
@login_required
def api_appointments():
    """Takvim için randevu API'si (JSON) - FullCalendar uyumlu"""
    start = request.args.get('start')
    end = request.args.get('end')
    
    query = Appointment.query.filter_by(user_id=current_user.id)
    
    if start:
        try:
            start_date = datetime.fromisoformat(start.replace('Z', ''))
            query = query.filter(Appointment.start_time >= start_date)
        except:
            pass
    
    if end:
        try:
            end_date = datetime.fromisoformat(end.replace('Z', ''))
            query = query.filter(Appointment.end_time <= end_date)
        except:
            pass
    
    appointments = query.all()
    
    events = [apt.to_calendar_event() for apt in appointments]
    
    return jsonify(events)


@dashboard_bp.route('/settings/schedule', methods=['GET', 'POST'])
@login_required
def settings_schedule():
    """Çalışma saatleri ayarları"""
    if request.method == 'POST':
        try:
            # Mevcut tüm çalışma saatlerini temizle
            Availability.query.filter_by(user_id=current_user.id).delete()
            
            # Her gün için kaydet
            for day in range(7):
                is_active = request.form.get(f'day_{day}_active') == 'on'
                
                if is_active:
                    start_time_str = request.form.get(f'day_{day}_start', '09:00')
                    end_time_str = request.form.get(f'day_{day}_end', '17:00')
                    
                    # String'i time objesine çevir
                    start_time = datetime.strptime(start_time_str, '%H:%M').time()
                    end_time = datetime.strptime(end_time_str, '%H:%M').time()
                    
                    availability = Availability(
                        user_id=current_user.id,
                        day_of_week=day,
                        start_time=start_time,
                        end_time=end_time,
                        is_active=True
                    )
                    db.session.add(availability)
            
            db.session.commit()
            flash('Çalışma saatleri güncellendi!', 'success')
            return redirect(url_for('dashboard.settings_schedule'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Hata: {str(e)}', 'error')
    
    # Mevcut çalışma saatlerini getir
    availability_dict = {}
    availabilities = Availability.query.filter_by(
        user_id=current_user.id
    ).order_by(Availability.day_of_week).all()
    
    for av in availabilities:
        availability_dict[av.day_of_week] = {
            'is_active': av.is_active,
            'start_time': av.start_time.strftime('%H:%M'),
            'end_time': av.end_time.strftime('%H:%M')
        }
    
    # Varsayılan değerler (hiç kayıt yoksa)
    for day in range(7):
        if day not in availability_dict:
            # Hafta içi varsayılan açık, hafta sonu kapalı
            availability_dict[day] = {
                'is_active': day < 5,  # 0-4 Pazartesi-Cuma
                'start_time': '09:00',
                'end_time': '17:00'
            }
    
    return render_template('dashboard/settings_schedule.html', 
                         availability=availability_dict)

@dashboard_bp.route('/finance')
@login_required
def finance():
    """Finans Raporu - Gelir ve islem gecmisi"""
    # Filtre parametresini al
    filter_period = request.args.get('period', 'this_month')
    
    today = datetime.utcnow()
    
    if filter_period == 'last_7_days':
        start_date = today - timedelta(days=7)
        end_date = today
        title = 'Son 7 GÃn'
    elif filter_period == 'this_month':
        start_date = today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if today.month == 12:
            end_date = today.replace(year=today.year + 1, month=1, day=1)
        else:
            end_date = today.replace(month=today.month + 1, day=1)
        title = 'Bu Ay'
    elif filter_period == 'last_month':
        if today.month == 1:
            start_date = today.replace(year=today.year - 1, month=12, day=1)
            end_date = today.replace(year=today.year, month=1, day=1)
        else:
            start_date = today.replace(month=today.month - 1, day=1)
            end_date = today.replace(month=today.month, day=1)
        title = 'GeÃen Ay'
    else:  # all_time
        start_date = datetime(2020, 1, 1)
        end_date = today + timedelta(days=1)
        title = 'TÃm Zamanlar'
    
    # ÃdenmiÅŸ randevularÄ Ãek
    paid_appointments = Appointment.query.filter(
        Appointment.user_id == current_user.id,
        Appointment.payment_status == 'paid',
        Appointment.start_time >= start_date,
        Appointment.start_time < end_date
    ).order_by(Appointment.start_time.desc()).all()
    
    # Toplam gelir
    total_revenue = sum([apt.paid_amount or 0 for apt in paid_appointments])
    total_count = len(paid_appointments)
    
    # Son 7 gÃnlÃk grafik verisi
    chart_data = []
    chart_labels = []
    
    if filter_period == 'last_7_days' or filter_period == 'this_month':
        days_to_show = 7 if filter_period == 'last_7_days' else min((end_date - start_date).days, 30)
        
        for i in range(days_to_show):
            day = start_date + timedelta(days=i)
            day_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
            day_end = day_start + timedelta(days=1)
            
            day_revenue = sum([
                apt.paid_amount or 0 
                for apt in paid_appointments 
                if day_start <= apt.start_time < day_end
            ])
            
            chart_data.append(float(day_revenue))
            chart_labels.append(day.strftime('%d.%m'))
    
    # Hizmet bazlÄ analiz
    service_stats = {}
    for apt in paid_appointments:
        service_name = apt.service.name if apt.service else 'BilinmeyenHizmet'
        if service_name not in service_stats:
            service_stats[service_name] = {'count': 0, 'revenue': 0}
        service_stats[service_name]['count'] += 1
        service_stats[service_name]['revenue'] += apt.paid_amount or 0
    
    return render_template('dashboard/finance.html',
                         appointments=paid_appointments[:20],  # Son 20 iÅŸlem
                         total_revenue=total_revenue,
                         total_count=total_count,
                         filter_period=filter_period,
                         period_title=title,
                         chart_data=chart_data,
                         chart_labels=chart_labels,
                         service_stats=service_stats)

