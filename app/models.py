"""
Project-R - Database Models
CRM ve Yönetim Paneli için gelişmiş veritabanı modelleri
"""
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import json

db = SQLAlchemy()


class User(UserMixin, db.Model):
    """
    İşletme Sahibi / Hizmet Sağlayıcı Modeli
    (Diş hekimi, Psikolog, Diyetisyen vb.)
    """
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    
    # Profil Bilgileri
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20))
    profession = db.Column(db.String(50), nullable=False)  # dentist, psychologist, dietitian, etc.
    business_name = db.Column(db.String(150))
    slug = db.Column(db.String(100), unique=True, index=True)  # Özel URL (örn: inci-klinik)
    about = db.Column(db.Text)  # Hakkımızda metni
    logo_url = db.Column(db.String(255))  # Logo dosya yolu
    
    # Ayarlar (JSON - Esneklik için)
    settings = db.Column(db.Text, default='{}')
    """
    Örnek settings içeriği:
    {
        "calendar_color": "#3b82f6",
        "working_hours": {"monday": {"start": "09:00", "end": "18:00"}, ...},
        "booking_buffer": 15,  # Randevular arası minimum süre (dakika)
        "auto_confirm": false,
        "reminder_enabled": true,
        "currency": "TRY",
        "language": "tr"
    }
    """
    
    # Durum ve Tarihler
    is_active = db.Column(db.Boolean, default=True)
    email_verified = db.Column(db.Boolean, default=False)
    subscription_tier = db.Column(db.String(20), default='free')  # free, basic, premium
    subscription_expires = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # İlişkiler
    customers = db.relationship('Customer', backref='provider', lazy='dynamic', cascade='all, delete-orphan')
    appointments = db.relationship('Appointment', backref='provider', lazy='dynamic', cascade='all, delete-orphan')
    services = db.relationship('Service', backref='provider', lazy='dynamic', cascade='all, delete-orphan')
    
    def set_password(self, password):
        """Şifreyi hash'leyerek kaydet"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Şifre doğrulaması"""
        return check_password_hash(self.password_hash, password)
    
    def get_settings(self):
        """Settings JSON'ını dictionary olarak döndür"""
        try:
            return json.loads(self.settings) if self.settings else {}
        except:
            return {}
    
    def update_settings(self, new_settings):
        """Settings dictionary'sini JSON olarak kaydet"""
        current = self.get_settings()
        current.update(new_settings)
        self.settings = json.dumps(current)
    
    def __repr__(self):
        return f'<User {self.email} - {self.profession}>'


class Customer(db.Model):
    """
    Müşteri/Hasta Modeli (CRM)
    Her işletmenin kendi müşteri veritabanı
    """
    __tablename__ = 'customers'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Kişisel Bilgiler
    full_name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(120))
    birth_date = db.Column(db.Date, nullable=True)
    gender = db.Column(db.String(10))  # male, female, other
    
    # Adres Bilgileri
    address = db.Column(db.Text)
    city = db.Column(db.String(50))
    
    # CRM Notları (Özel ve Gizli)
    notes = db.Column(db.Text)
    """
    Doktorun/Uzmanın aldığı özel notlar:
    - Geçmiş şikayetler
    - Alerji bilgileri
    - Tedavi notları
    - Özel istekler
    """
    
    # Etiketler (JSON Array olarak saklanabilir)
    tags = db.Column(db.Text, default='[]')  # ["VIP", "Düzenli Müşteri", "Takip Gerekli"]
    
    # İstatistikler
    total_appointments = db.Column(db.Integer, default=0)
    total_spent = db.Column(db.Float, default=0.0)
    last_visit = db.Column(db.DateTime, nullable=True)
    
    # Durum
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # İlişkiler
    appointments = db.relationship('Appointment', backref='customer', lazy='dynamic', cascade='all, delete-orphan')
    
    def get_tags(self):
        """Etiketleri liste olarak döndür"""
        try:
            return json.loads(self.tags) if self.tags else []
        except:
            return []
    
    def add_tag(self, tag):
        """Yeni etiket ekle"""
        tags = self.get_tags()
        if tag not in tags:
            tags.append(tag)
            self.tags = json.dumps(tags)
    
    def get_age(self):
        """Yaşı hesapla"""
        if self.birth_date:
            today = datetime.today().date()
            return today.year - self.birth_date.year - ((today.month, today.day) < (self.birth_date.month, self.birth_date.day))
        return None
    
    def to_dict(self):
        """Customer objesini dictionary'ye çevir"""
        return {
            'id': self.id,
            'full_name': self.full_name,
            'phone': self.phone,
            'email': self.email or '',
            'birth_date': self.birth_date.isoformat() if self.birth_date else '',
            'gender': self.gender or '',
            'address': self.address or '',
            'city': self.city or '',
            'notes': self.notes or '',
            'total_appointments': self.total_appointments,
            'total_spent': self.total_spent
        }
    
    def __repr__(self):
        return f'<Customer {self.full_name} - {self.phone}>'


class Service(db.Model):
    """
    Hizmet/İşlem Modeli
    (Örn: Diş Temizliği, Psikoterapi Seansı, Beslenme Danışmanlığı)
    """
    __tablename__ = 'services'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Hizmet Bilgileri
    name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    duration = db.Column(db.Integer, nullable=False, default=30)  # dakika
    price = db.Column(db.Float, nullable=False, default=0.0)
    
    # Kapora Ayarları
    requires_deposit = db.Column(db.Boolean, default=False)
    deposit_amount = db.Column(db.Float, default=0.0)  # Sabit tutar veya...
    deposit_percentage = db.Column(db.Integer, default=0)  # ...yüzde olarak
    
    # Görünürlük ve Durum
    is_active = db.Column(db.Boolean, default=True)
    is_public = db.Column(db.Boolean, default=True)  # Online rezervasyonda görünsün mü?
    is_online = db.Column(db.Boolean, default=False)  # Online görüşme mi, fiziksel mi?
    color = db.Column(db.String(7), default='#3b82f6')  # Takvimde renk
    
    # Sıralama
    sort_order = db.Column(db.Integer, default=0)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # İlişkiler
    appointments = db.relationship('Appointment', backref='service', lazy='dynamic')
    
    def get_deposit_amount(self):
        """Kapora tutarını hesapla"""
        if not self.requires_deposit:
            return 0.0
        if self.deposit_amount > 0:
            return self.deposit_amount
        if self.deposit_percentage > 0:
            return self.price * (self.deposit_percentage / 100)
        return 0.0
    
    def __repr__(self):
        return f'<Service {self.name} - {self.duration}dk - {self.price}₺>'


class Appointment(db.Model):
    """
    Randevu Modeli
    Sistem'in kalbi - Tüm rezervasyon ve ödeme bilgileri
    """
    __tablename__ = 'appointments'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # İlişkiler
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id', ondelete='CASCADE'), nullable=False, index=True)
    service_id = db.Column(db.Integer, db.ForeignKey('services.id', ondelete='SET NULL'), nullable=True)
    
    # Zaman Bilgileri
    start_time = db.Column(db.DateTime, nullable=False, index=True)
    end_time = db.Column(db.DateTime, nullable=False)
    
    # Durum Yönetimi
    status = db.Column(db.String(20), default='pending', nullable=False)
    """
    Statü Açıklamaları:
    - pending: Onay bekliyor
    - confirmed: Onaylandı
    - completed: Tamamlandı
    - cancelled: İptal edildi
    - no_show: Gelme geldi
    """
    
    # Ödeme Bilgileri
    payment_status = db.Column(db.String(20), default='unpaid', nullable=False)
    """
    - unpaid: Ödenmedi
    - partial: Kısmi ödendi (kapora)
    - paid: Tam ödendi
    """
    
    total_price = db.Column(db.Float, default=0.0)
    deposit_amount = db.Column(db.Float, default=0.0)  # Alınan kapora
    paid_amount = db.Column(db.Float, default=0.0)     # Toplam ödenen
    
    # Notlar
    customer_note = db.Column(db.Text)  # Müşterinin notu (randevu alırken)
    provider_note = db.Column(db.Text)  # Hizmet sağlayıcının notu (gizli)
    cancellation_reason = db.Column(db.Text)  # İptal nedeni
    
    # Hatırlatma
    reminder_sent = db.Column(db.Boolean, default=False)
    reminder_sent_at = db.Column(db.DateTime, nullable=True)
    
    # Tarihler
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    cancelled_at = db.Column(db.DateTime, nullable=True)
    
    def get_duration_minutes(self):
        """Randevu süresini dakika olarak hesapla"""
        if self.start_time and self.end_time:
            delta = self.end_time - self.start_time
            return int(delta.total_seconds() / 60)
        return 0
    
    def get_remaining_balance(self):
        """Kalan bakiye"""
        return self.total_price - self.paid_amount
    
    def is_paid_in_full(self):
        """Tam ödendi mi?"""
        return self.paid_amount >= self.total_price
    
    def can_cancel(self):
        """İptal edilebilir mi? (Belirli bir süre öncesinde)"""
        if self.status in ['cancelled', 'completed']:
            return False
        # Randevuya 24 saatten az kaldıysa iptal edilemesin (iş kuralı örneği)
        if self.start_time:
            hours_until = (self.start_time - datetime.utcnow()).total_seconds() / 3600
            return hours_until > 24
        return True
    
    def __repr__(self):
        return f'<Appointment {self.id} - {self.status} - {self.start_time}>'
    
    def to_calendar_event(self):
        """FullCalendar için event objesi döndür"""
        return {
            'id': self.id,
            'title': f"{self.customer.full_name if self.customer else 'Müşteri'} - {self.service.name if self.service else 'Hizmet'}",
            'start': self.start_time.isoformat(),
            'end': self.end_time.isoformat(),
            'backgroundColor': self.service.color if self.service else '#3b82f6',
            'borderColor': self.service.color if self.service else '#3b82f6',
            'extendedProps': {
                'customer': self.customer.full_name if self.customer else '',
                'phone': self.customer.phone if self.customer else '',
                'service': self.service.name if self.service else '',
                'price': self.total_price,
                'status': self.status,
                'payment_status': self.payment_status,
                'notes': self.customer_note or ''
            }
        }


class Availability(db.Model):
    """
    Çalışma Saatleri Modeli
    Hizmet sağlayıcının haftalık çalışma programı
    """
    __tablename__ = 'availability'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Gün bilgisi (0=Pazartesi, 6=Pazar)
    day_of_week = db.Column(db.Integer, nullable=False)  # 0-6
    
    # Saat aralığı
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    
    # Aktif mi?
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    
    # Tarihler
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Unique constraint: Her gün için tek kayıt
    __table_args__ = (
        db.UniqueConstraint('user_id', 'day_of_week', name='unique_user_day'),
    )
    
    @staticmethod
    def get_day_name(day_number):
        """Gün numarasını Türkçe isme çevir"""
        days = ['Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi', 'Pazar']
        return days[day_number] if 0 <= day_number <= 6 else ''
    
    def __repr__(self):
        return f'<Availability {self.get_day_name(self.day_of_week)} {self.start_time}-{self.end_time}>'


# Index'ler (Performans için)
db.Index('idx_customer_user', Customer.user_id, Customer.is_active)
db.Index('idx_appointment_user_time', Appointment.user_id, Appointment.start_time)
db.Index('idx_appointment_status', Appointment.status)
db.Index('idx_availability_user', Availability.user_id, Availability.day_of_week)
