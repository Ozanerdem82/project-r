"""
Main Blueprint - Ana sayfa ve genel sayfalar
"""
from flask import Blueprint

main_bp = Blueprint('main', __name__)

from app.main import routes
