"""
Project-R - Application Factory
Flask uygulama fabrikasÄ± ve extension'larÄ±n baÅŸlatÄ±lmasÄ±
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
    
    # YapÄ±landÄ±rmayÄ± yÃ¼kle
    app.config.from_object(config[config_name])
    
    # Extension'larÄ± baÅŸlat
    db.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)
    login_manager.init_app(app)
    
    # Login Manager AyarlarÄ±
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'LÃ¼tfen bu sayfaya eriÅŸmek iÃ§in giriÅŸ yapÄ±n.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        """Flask-Login iÃ§in kullanÄ±cÄ± yÃ¼kleme callback'i"""
        return User.query.get(int(user_id))
    
    # Blueprint'leri kaydet
    register_blueprints(app)
    
    # Error handler'larÄ± kaydet
    register_error_handlers(app)
    
    # Template context processor'larÄ± kaydet
    register_template_helpers(app)
    
    # Shell context (flask shell iÃ§in)
    @app.shell_context_processor
    def make_shell_context():
        """Flask shell iÃ§in otomatik import'lar"""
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
        """TÃ¼m template'lerde kullanÄ±labilir yardÄ±mcÄ± fonksiyonlar"""
        return {
            'now': datetime.utcnow,
            'app_name': 'Project-R',
            'app_version': '1.0.0'
        }
    
    @app.template_filter('datetime')
    def format_datetime(value, format='%d.%m.%Y %H:%M'):
        """Datetime formatÄ± iÃ§in custom filter"""
        if value is None:
            return ''
        return value.strftime(format)
    
    @app.template_filter('currency')
    def format_currency(value):
        """Para birimi formatÄ±"""
        if value is None:
            return '0,00 â‚º'
        return f'{value:,.2f} â‚º'.replace(',', 'X').replace('.', ',').replace('X', '.')


    # Create database tables (Production için gerekli)
    with app.app_context():
        db.create_all()

    return app
