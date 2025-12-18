from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import datetime, timedelta
import socket

app = Flask(__name__)
app.secret_key = "gizli_anahtar_yurt"

MACHINES = [1, 2, 3, 4]
TIME_SLOTS = ["07:00 - 10:30", "10:30 - 13:00", "13:00 - 17:00", "17:00 - 19:30", "19:30 - 22:00"]

def get_db():
    conn = sqlite3.connect('camasirhane.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT, machine INT, day TEXT, slot TEXT, name TEXT, phone TEXT, pin TEXT)''')
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def index():
    # Gelecek 7 günü hesapla
    date_list = []
    for i in range(7):
        d = datetime.now() + timedelta(days=i)
        date_list.append({
            "value": d.strftime("%Y-%m-%d"),   # Veritabanı için (2025-12-18)
            "display": d.strftime("%d.%m.%Y")  # Ekranda görünecek (18.12.2025)
        })

    selected_day = request.args.get('day', date_list[0]['value'])
    
    conn = get_db()
    bookings = conn.execute('SELECT * FROM appointments WHERE day = ?', (selected_day,)).fetchall()
    conn.close()

    booked_slots = {(b['machine'], b['slot']): b for b in bookings}

    return render_template('index.html', machines=MACHINES, slots=TIME_SLOTS, 
                           booked_slots=booked_slots, selected_day=selected_day, dates=date_list)

@app.route('/book', methods=['POST'])
def book():
    m, s, d = int(request.form['machine']), request.form['slot'], request.form['day']
    n, p, pin = request.form['name'], request.form['phone'], request.form['pin']

    conn = get_db()
    if conn.execute('SELECT * FROM appointments WHERE machine=? AND slot=? AND day=?', (m, s, d)).fetchone():
        flash('Bu saat maalesef doldu!', 'danger')
    else:
        conn.execute('INSERT INTO appointments (machine, day, slot, name, phone, pin) VALUES (?,?,?,?,?,?)', (m, d, s, n, p, pin))
        conn.commit()
        flash(f'Randevu alındı! İptal şifren: {pin}', 'success')
    conn.close()
    return redirect(url_for('index', day=d))

@app.route('/delete', methods=['POST'])
def delete_appointment():
    appt_id, pin = request.form['appt_id'], request.form['pin']
    conn = get_db()
    appt = conn.execute('SELECT * FROM appointments WHERE id=?', (appt_id,)).fetchone()
    
    if appt and appt['pin'] == pin:
        conn.execute('DELETE FROM appointments WHERE id=?', (appt_id,))
        conn.commit()
        flash('Randevu silindi.', 'warning')
    else:
        flash('Hatalı şifre!', 'danger')
    
    conn.close()
    return redirect(request.referrer)

if __name__ == '__main__':
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
    except: ip = "127.0.0.1"
    
    print(f"\n >>> GİRİŞ LİNKİ: http://{ip} \n")
    app.run(debug=True, host='0.0.0.0', port=80)