from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import sqlite3
import os
from datetime import datetime, date

app = Flask(__name__)
app.secret_key = 'tusmo_homes_secret_key_2024'

DATABASE = 'tusmo_homes.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            guest_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT NOT NULL,
            check_in TEXT NOT NULL,
            check_out TEXT NOT NULL,
            guests INTEGER NOT NULL,
            room_type TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS contacts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/book', methods=['POST'])
def book():
    try:
        guest_name = request.form.get('guest_name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        check_in = request.form.get('check_in', '').strip()
        check_out = request.form.get('check_out', '').strip()
        guests = request.form.get('guests', 1)
        room_type = request.form.get('room_type', 'Deluxe Double Room')

        if not all([guest_name, email, phone, check_in, check_out]):
            flash('Please fill in all required fields.', 'error')
            return redirect(url_for('index') + '#booking')

        conn = get_db()
        conn.execute('''
            INSERT INTO bookings (guest_name, email, phone, check_in, check_out, guests, room_type)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (guest_name, email, phone, check_in, check_out, guests, room_type))
        conn.commit()
        conn.close()

        flash(f'Booking confirmed! Thank you {guest_name}. We\'ll contact you at {email} shortly.', 'success')
        return redirect(url_for('index') + '#booking')

    except Exception as e:
        flash('An error occurred. Please try again.', 'error')
        return redirect(url_for('index') + '#booking')

@app.route('/contact', methods=['POST'])
def contact():
    try:
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        message = request.form.get('message', '').strip()

        if not all([name, email, message]):
            flash('Please fill in all fields.', 'error')
            return redirect(url_for('index') + '#contact')

        conn = get_db()
        conn.execute('INSERT INTO contacts (name, email, message) VALUES (?, ?, ?)',
                     (name, email, message))
        conn.commit()
        conn.close()

        flash('Message sent! We\'ll get back to you within 24 hours.', 'success')
        return redirect(url_for('index') + '#contact')

    except Exception as e:
        flash('Failed to send message. Please try again.', 'error')
        return redirect(url_for('index') + '#contact')

@app.route('/check-availability', methods=['POST'])
def check_availability():
    data = request.get_json()
    check_in = data.get('check_in')
    check_out = data.get('check_out')

    if not check_in or not check_out:
        return jsonify({'available': False, 'message': 'Invalid dates'})

    conn = get_db()
    conflicts = conn.execute('''
        SELECT COUNT(*) as count FROM bookings
        WHERE NOT (check_out <= ? OR check_in >= ?)
    ''', (check_in, check_out)).fetchone()
    conn.close()

    available = conflicts['count'] == 0
    return jsonify({
        'available': available,
        'message': 'Room available!' if available else 'Room not available for selected dates'
    })

@app.route('/admin')
def admin():
    conn = get_db()
    bookings = conn.execute('SELECT * FROM bookings ORDER BY created_at DESC').fetchall()
    contacts = conn.execute('SELECT * FROM contacts ORDER BY created_at DESC').fetchall()
    conn.close()
    return render_template('admin.html', bookings=bookings, contacts=contacts)

@app.route('/admin/delete-booking/<int:id>', methods=['POST'])
def delete_booking(id):
    conn = get_db()
    conn.execute('DELETE FROM bookings WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash('Booking deleted.', 'success')
    return redirect(url_for('admin'))
    
init_db()

if __name__ == '__main__':
    app.run(debug=True)
