"""
Main Routes - Ana sayfa rotaları
"""
from flask import render_template
from app.main import main_bp

# Booking routes'ı import et
from app.main import booking_routes


@main_bp.route('/')
def index():
    """Ana sayfa / Landing page"""
    return render_template('main/index.html')


@main_bp.route('/about')
def about():
    """Hakkımızda sayfası"""
    return render_template('main/about.html')


@main_bp.route('/pricing')
def pricing():
    """Fiyatlandırma sayfası"""
    return render_template('main/pricing.html')


@main_bp.route('/contact')
def contact():
    """İletişim sayfası"""
    return render_template('main/contact.html')
