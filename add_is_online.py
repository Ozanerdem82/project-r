import sqlite3
import os

# Database dosyasının tam yolunu bul
db_path = os.path.join(os.path.dirname(__file__), 'instance', 'project_r.db')
if not os.path.exists(db_path):
    db_path = os.path.join(os.path.dirname(__file__), 'project_r.db')

print(f"Database yolu: {db_path}")

# Database'e bağlan
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

try:
    # is_online kolonunu ekle
    cursor.execute('ALTER TABLE services ADD COLUMN is_online BOOLEAN DEFAULT 0')
    conn.commit()
    print("✓ is_online kolonu başarıyla eklendi!")
except sqlite3.OperationalError as e:
    if 'duplicate column name' in str(e).lower():
        print("✓ is_online kolonu zaten mevcut")
    else:
        print(f"✗ Hata: {e}")
finally:
    conn.close()
