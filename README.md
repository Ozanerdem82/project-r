# Project-R - Randevu Yönetim Sistemi 🚀

Modern ve profesyonel randevu yönetim platformu. Serbest çalışan profesyoneller için tasarlanmış SaaS çözümü.

## ✨ Özellikler

- 📊 **Dashboard**: Gerçek zamanlı istatistikler ve grafikler
- 📅 **Takvim**: FullCalendar ile görsel randevu yönetimi
- 👥 **CRM**: Müşteri profilleri ve randevu geçmişi
- 💰 **Finans**: Gelir grafikleri ve işlem raporları
- 🌐 **Public Booking**: Açık rezervasyon sistemi
- ⚙️ **Ayarlar**: Çalışma saatleri ve işletme bilgileri

## 🛠️ Teknolojiler

**Backend:** Flask 3.0, SQLAlchemy, PostgreSQL  
**Frontend:** Tailwind CSS, Alpine.js, FullCalendar, Chart.js  
**Deployment:** Render.com, Gunicorn

## 📦 Lokal Kurulum

### 1. Gereksinimler
- Python 3.12+
- pip
- Git

### 2. Kurulum Adımları

\`\`\`bash
# 1. Repo'yu klonlayın
git clone <repo-url>
cd project-r

# 2. Virtual environment oluşturun
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\\Scripts\\activate     # Windows

# 3. Bağımlılıkları yükleyin
pip install -r requirements.txt

# 4. Environment dosyasını hazırlayın
cp .env.example .env
# .env dosyasını düzenleyin

# 5. Veritabanını başlatın
flask db upgrade

# 6. Çalıştırın
python run.py
\`\`\`

Tarayıcıda: **http://127.0.0.1:5000**

## 🌐 Render.com'a Deploy

### Adım 1: PostgreSQL Database Oluşturun
1. [render.com](https://render.com) → **New** → **PostgreSQL**
2. Free plan seçin
3. **Internal Database URL**'yi kopyalayın

### Adım 2: Web Service Oluşturun
1. **New** → **Web Service**
2. GitHub reposunu bağlayın
3. Ayarlar:
   - **Build Command:** `./build.sh`
   - **Start Command:** `gunicorn run:app`
   - **Environment:** Python 3

### Adım 3: Environment Variables
\`\`\`
SECRET_KEY=super-gizli-anahtar-min-32-karakter
DATABASE_URL=<PostgreSQL Internal URL>
FLASK_ENV=production
BASE_URL=https://your-app.onrender.com
\`\`\`

### Adım 4: Deploy!
**Manual Deploy** → **Deploy latest commit**

## 📁 Proje Yapısı

\`\`\`
project-r/
├── app/                 # Ana uygulama
│   ├── auth/           # Giriş/Kayıt
│   ├── dashboard/      # Dashboard routes
│   ├── main/           # Public booking
│   ├── templates/      # HTML şablonlar
│   ├── static/         # CSS, JS, images
│   └── models.py       # Database modelleri
├── migrations/         # DB migration'ları
├── config.py           # Konfigürasyon
├── run.py              # Entry point
├── Procfile            # Render config
├── build.sh            # Build script
└── requirements.txt    # Python paketleri
\`\`\`

## 🔐 Production Checklist

- [x] `SECRET_KEY` değiştirildi
- [x] `DATABASE_URL` PostgreSQL
- [x] `FLASK_ENV=production`
- [x] `.env` dosyası `.gitignore`'da
- [x] Gunicorn kurulu

## 🐛 Sorun Giderme

**Database Migration Hatası:**
\`\`\`bash
flask db stamp head
flask db upgrade
\`\`\`

**Build Hatası (Render):**
- Environment variables doğru girilmiş mi kontrol edin
- Render loglarını inceleyin

## 📞 İletişim

Sorularınız için: **ozanerdem1903@gmail.com**

---

**MIT License** - Ticari kullanım için uygun ✅
