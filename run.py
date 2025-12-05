"""
Project-R - Application Entry Point
Flask uygulamasını başlatır
"""
import os
from app import create_app
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()

# Yapılandırma ortamını belirle
config_name = os.environ.get('FLASK_ENV', 'development')

# Flask uygulamasını oluştur
app = create_app(config_name)

if __name__ == '__main__':
    # Geliştirme sunucusunu başlat
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=app.config['DEBUG']
    )
