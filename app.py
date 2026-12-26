import os
import secrets
import socket
import sqlite3
from datetime import datetime, timedelta

from flask import Flask, abort, flash, redirect, render_template, request, url_for
from werkzeug.security import check_password_hash, generate_password_hash

app = Flask(__name__)
# Anahtar koda yazılmaz: ortam değişkeni yoksa her açılışta rastgele üretilir.
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
DB_PATH = os.environ.get("DB_PATH", "camasirhane.db")

MACHINES = [1, 2, 3, 4]
TIME_SLOTS = ["07:00 - 10:30", "10:30 - 13:00", "13:00 - 17:00", "17:00 - 19:30", "19:30 - 22:00"]
DAYS_AHEAD = 7


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    # UNIQUE: aynı makine + gün + saat, iki kişi aynı anda bassa bile bir kez alınabilir.
    conn.execute('''CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        machine INTEGER NOT NULL,
        day TEXT NOT NULL,
        slot TEXT NOT NULL,
        name TEXT NOT NULL,
        phone TEXT,
        pin_hash TEXT NOT NULL,
        UNIQUE (machine, day, slot))''')
    conn.commit()
    conn.close()


init_db()


def upcoming_days():
    today = datetime.now()
    days = [today + timedelta(days=i) for i in range(DAYS_AHEAD)]
    return [{"value": d.strftime("%Y-%m-%d"), "display": d.strftime("%d.%m.%Y")} for d in days]


@app.route('/')
def index():
    dates = upcoming_days()
    selected_day = request.args.get('day', dates[0]['value'])

    conn = get_db()
    bookings = conn.execute('SELECT * FROM appointments WHERE day = ?', (selected_day,)).fetchall()
    conn.close()

    booked_slots = {(b['machine'], b['slot']): b for b in bookings}
    return render_template('index.html', machines=MACHINES, slots=TIME_SLOTS,
                           booked_slots=booked_slots, selected_day=selected_day, dates=dates)


@app.route('/book', methods=['POST'])
def book():
    machine = request.form.get('machine', type=int)
    slot, day = request.form.get('slot'), request.form.get('day')
    name = request.form.get('name', '').strip()
    phone = request.form.get('phone', '').strip()
    pin = request.form.get('pin', '')

    valid_days = [d['value'] for d in upcoming_days()]
    if machine not in MACHINES or slot not in TIME_SLOTS or day not in valid_days or not name or not pin:
        abort(400)

    conn = get_db()
    try:
        conn.execute('INSERT INTO appointments (machine, day, slot, name, phone, pin_hash) VALUES (?,?,?,?,?,?)',
                     (machine, day, slot, name, phone, generate_password_hash(pin)))
        conn.commit()
        flash('Randevu alındı! İptal şifreni unutma.', 'success')
    except sqlite3.IntegrityError:
        flash('Bu saat maalesef doldu!', 'danger')
    finally:
        conn.close()
    return redirect(url_for('index', day=day))


@app.route('/delete', methods=['POST'])
def delete_appointment():
    appt_id, pin = request.form.get('appt_id'), request.form.get('pin', '')
    conn = get_db()
    appt = conn.execute('SELECT * FROM appointments WHERE id = ?', (appt_id,)).fetchone()

    if appt and check_password_hash(appt['pin_hash'], pin):
        conn.execute('DELETE FROM appointments WHERE id = ?', (appt_id,))
        conn.commit()
        flash('Randevu silindi.', 'warning')
    else:
        flash('Hatalı şifre!', 'danger')

    conn.close()
    return redirect(url_for('index', day=appt['day']) if appt else url_for('index'))


def local_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("8.8.8.8", 80))
            return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"


if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    print(f"\n >>> GİRİŞ LİNKİ: http://{local_ip()}:{port} \n")
    app.run(host='0.0.0.0', port=port)
