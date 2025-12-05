"""
Auth Forms - Giriş ve kayıt formları
"""
from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SelectField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, ValidationError
from app.models import User


class LoginForm(FlaskForm):
    """Giriş formu"""
    email = StringField('E-posta', validators=[
        DataRequired(message='E-posta adresi gerekli.'),
        Email(message='Geçerli bir e-posta adresi girin.')
    ])
    password = PasswordField('Şifre', validators=[
        DataRequired(message='Şifre gerekli.')
    ])
    remember_me = BooleanField('Beni Hatırla')
    submit = SubmitField('Giriş Yap')


class RegistrationForm(FlaskForm):
    """Kayıt formu"""
    full_name = StringField('Ad Soyad', validators=[
        DataRequired(message='Ad Soyad gerekli.'),
        Length(min=3, max=100, message='Ad Soyad 3-100 karakter arasında olmalı.')
    ])
    
    email = StringField('E-posta', validators=[
        DataRequired(message='E-posta adresi gerekli.'),
        Email(message='Geçerli bir e-posta adresi girin.')
    ])
    
    phone = StringField('Telefon', validators=[
        DataRequired(message='Telefon numarası gerekli.'),
        Length(min=10, max=20, message='Geçerli bir telefon numarası girin.')
    ])
    
    profession = SelectField('Mesleğiniz', choices=[
        ('dentist', 'Diş Hekimi'),
        ('psychologist', 'Psikolog'),
        ('dietitian', 'Diyetisyen'),
        ('physiotherapist', 'Fizyoterapist'),
        ('beautician', 'Güzellik Uzmanı'),
        ('veterinarian', 'Veteriner'),
        ('other', 'Diğer')
    ], validators=[DataRequired(message='Meslek seçimi gerekli.')])
    
    business_name = StringField('İşletme Adı', validators=[
        Length(max=150, message='İşletme adı en fazla 150 karakter olabilir.')
    ])
    
    password = PasswordField('Şifre', validators=[
        DataRequired(message='Şifre gerekli.'),
        Length(min=6, message='Şifre en az 6 karakter olmalı.')
    ])
    
    password2 = PasswordField('Şifre Tekrar', validators=[
        DataRequired(message='Şifre tekrarı gerekli.'),
        EqualTo('password', message='Şifreler eşleşmiyor.')
    ])
    
    submit = SubmitField('Kayıt Ol')
    
    def validate_email(self, email):
        """E-posta benzersizliği kontrolü"""
        user = User.query.filter_by(email=email.data.lower()).first()
        if user is not None:
            raise ValidationError('Bu e-posta adresi zaten kullanılıyor.')
