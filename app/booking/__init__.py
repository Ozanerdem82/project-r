"""
Booking Blueprint - Online randevu alma sistemi
"""
from flask import Blueprint

booking_bp = Blueprint('booking', __name__, url_prefix='/booking')

from app.booking import routes
