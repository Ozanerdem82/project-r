"""
Project-R - Application Factory
Flask uygulama fabrikası ve extension'ların başlatılması
"""
from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_mail import Mail
from config import config
from app.models import db, User

# Extension'lar
login_manager = LoginManager()
migrate = Migrate()
mail = Mail()


def create_app(config_name='default'):
    """
    Application Factory Pattern
    
    Args:
        config_name: 'development', 'testing', 'production' veya 'default'
    
    Returns:
        Flask app instance
    """
    app = Flask(__name__)
    
    # Yapılandırmayı yükle
    app.config.from_object(config[config_name])
    
    # Extension'ları başlat
    db.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)
    login_manager.init_app(app)
    
    # Login Manager Ayarları
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Lütfen bu sayfaya erişmek için giriş yapın.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        """Flask-Login için kullanıcı yükleme callback'i"""
        return User.query.get(int(user_id))
    
    # Blueprint'leri kaydet
    register_blueprints(app)
    
    # Error handler'ları kaydet
    register_error_handlers(app)
    
    # Template context processor'ları kaydet
    register_template_helpers(app)
    
    # Shell context (flask shell için)
    @app.shell_context_processor
    def make_shell_context():
        """Flask shell için otomatik import'lar"""
        from app.models import User, Customer, Service, Appointment
        return {
            'db': db,
            'User': User,
            'Customer': Customer,
            'Service': Service,
            'Appointment': Appointment
        }
    
    return app


def register_blueprints(app):
    """Blueprint'leri uygulamaya kaydet"""
    from app.auth import auth_bp
    from app.main import main_bp
    from app.dashboard import dashboard_bp
    from app.booking import booking_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(booking_bp)


def register_error_handlers(app):
    """Global error handler'lar"""
    from flask import render_template
    
    @app.errorhandler(404)
    def not_found_error(error):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500
    
    @app.errorhandler(403)
    def forbidden_error(error):
        return render_template('errors/403.html'), 403


def register_template_helpers(app):
    """Template context processor'lar ve filter'lar"""
    from datetime import datetime
    
    @app.context_processor
    def utility_processor():
        """Tüm template'lerde kullanılabilir yardımcı fonksiyonlar"""
        return {
            'now': datetime.utcnow,
            'app_name': 'Project-R',
            'app_version': '1.0.0'
        }
    
    @app.template_filter('datetime')
    def format_datetime(value, format='%d.%m.%Y %H:%M'):
        """Datetime formatı için custom filter"""
        if value is None:
            return ''
        return value.strftime(format)
    
    @app.template_filter('currency')
    def format_currency(value):
        """Para birimi formatı"""
        if value is None:
            return '0,00 ₺'
        return f'{value:,.2f} ₺'.replace(',', 'X').replace('.', ',').replace('X', '.')
