"""
Auth Blueprint - Giriş/Kayıt/Çıkış İşlemleri
"""
from flask import Blueprint

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

from app.auth import routes
