from flask import Flask, render_template, request, redirect, session, flash, url_for
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = "secret123"  # Change this to a random secret key in production

# -----------------------
# DATABASE CONNECTION
# -----------------------
def get_db_connection():
    """Create a database connection"""
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn


# -----------------------
# HOME ROUTE
# -----------------------
@app.route('/')
def home():
    """Redirect to login page"""
    return redirect('/login')


# -----------------------
# REGISTER (PATIENT / DOCTOR)
# -----------------------
@app.route('/register', methods=['GET', 'POST'])
def register():
    """Handle user registration for both patients and doctors"""
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')

        # Validate input
        if not all([name, email, password, role]):
            flash('All fields are required!', 'error')
            return render_template('register.html')

        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if email already exists
        cursor.execute("SELECT * FROM users WHERE email=?", (email,))
        if cursor.fetchone():
            conn.close()
            flash('Email already registered!', 'error')
            return render_template('register.html')

        try:
            cursor.execute(
                "INSERT INTO users (name, email, password, role) VALUES (?, ?, ?, ?)",
                (name, email, password, role)
            )
            user_id = cursor.lastrowid
            
            # If registering as a doctor, add to doctors table
            if role == 'doctor':
                specialization = request.form.get('specialization', 'General')
                cursor.execute(
                    "INSERT INTO doctors (user_id, name, specialization) VALUES (?, ?, ?)",
                    (user_id, name, specialization)
                )
            
            conn.commit()
            conn.close()
            flash('Registration successful! Please login.', 'success')
            return redirect('/login')
        except Exception as e:
            conn.close()
            flash(f'Registration failed: {str(e)}', 'error')
            return render_template('register.html')

    return render_template('register.html')


# -----------------------
# LOGIN
# -----------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Handle user login"""
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        if not email or not password:
            flash('Email and password are required!', 'error')
            return render_template('login.html')

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['role'] = user['role']
            session['email'] = user['email']

            flash(f'Welcome back, {user["name"]}!', 'success')
            
            if user['role'] == 'doctor':
                return redirect('/doctor/dashboard')
            else:
                return redirect('/patient/dashboard')
        else:
            flash('Invalid email or password!', 'error')
            return render_template('login.html')

    return render_template('login.html')


# -----------------------
# LOGOUT
# -----------------------
@app.route('/logout')
def logout():
    """Handle user logout"""
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect('/login')


# -----------------------
# DOCTOR DASHBOARD
# -----------------------
@app.route('/doctor/dashboard')
def doctor_dashboard():
    """Display doctor's dashboard with appointments"""
    if 'user_id' not in session or session.get('role') != 'doctor':
        flash('Please login as a doctor to access this page.', 'error')
        return redirect('/login')

    doctor_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get doctor's appointments with patient details
    cursor.execute("""
        SELECT 
            a.id,
            a.date,
            a.time,
            a.status,
            u.name as patient_name,
            u.email as patient_email
        FROM appointments a
        JOIN users u ON a.patient_id = u.id
        WHERE a.doctor_id = ?
        ORDER BY a.date DESC, a.time DESC
    """, (doctor_id,))
    appointments = cursor.fetchall()
    
    # Get doctor's availability slots
    cursor.execute("""
        SELECT id, date, time, status 
        FROM availability 
        WHERE doctor_id = ?
        ORDER BY date DESC, time DESC
    """, (doctor_id,))
    availability_slots = cursor.fetchall()
    
    conn.close()

    return render_template('doctor_dashboard.html', 
                         appointments=appointments,
                         availability_slots=availability_slots,
                         user_name=session['user_name'])


# -----------------------
# DOCTOR AVAILABILITY
# -----------------------
@app.route('/doctor/availability', methods=['GET', 'POST'])
def doctor_availability():
    """Handle doctor availability management"""
    if 'user_id' not in session or session.get('role') != 'doctor':
        flash('Please login as a doctor to access this page.', 'error')
        return redirect('/login')

    doctor_id = session['user_id']

    if request.method == 'POST':
        date = request.form.get('date')
        time = request.form.get('time')

        if not date or not time:
            flash('Date and time are required!', 'error')
            return render_template('doctor_availability.html')

        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Check if slot already exists
        cursor.execute(
            "SELECT * FROM availability WHERE doctor_id=? AND date=? AND time=?",
            (doctor_id, date, time)
        )
        if cursor.fetchone():
            conn.close()
            flash('This time slot already exists!', 'error')
            return render_template('doctor_availability.html')

        try:
            cursor.execute(
                "INSERT INTO availability (doctor_id, date, time, status) VALUES (?, ?, ?, ?)",
                (doctor_id, date, time, 'available')
            )
            conn.commit()
            conn.close()
            flash('Availability added successfully!', 'success')
            return redirect('/doctor/dashboard')
        except Exception as e:
            conn.close()
            flash(f'Error adding availability: {str(e)}', 'error')

    return render_template('doctor_availability.html', user_name=session['user_name'])


# -----------------------
# PATIENT DASHBOARD
# -----------------------
@app.route('/patient/dashboard')
def patient_dashboard():
    """Display patient's dashboard with appointments"""
    if 'user_id' not in session or session.get('role') != 'patient':
        flash('Please login as a patient to access this page.', 'error')
        return redirect('/login')

    patient_id = session['user_id']

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get patient's appointments with doctor details
    cursor.execute("""
        SELECT 
            a.id,
            a.date,
            a.time,
            a.status,
            u.name as doctor_name,
            d.specialization
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.user_id
        JOIN users u ON d.user_id = u.id
        WHERE a.patient_id = ?
        ORDER BY a.date DESC, a.time DESC
    """, (patient_id,))
    appointments = cursor.fetchall()
    
    # Get list of all doctors for booking
    cursor.execute("""
        SELECT 
            u.id,
            u.name,
            d.specialization
        FROM users u
        JOIN doctors d ON u.id = d.user_id
        WHERE u.role = 'doctor'
    """)
    doctors = cursor.fetchall()
    
    conn.close()

    return render_template('patient_dashboard.html', 
                         appointments=appointments,
                         doctors=doctors,
                         user_name=session['user_name'])


# -----------------------
# VIEW AVAILABLE DOCTORS
# -----------------------
@app.route('/doctors')
def view_doctors():
    """View all available doctors"""
    if 'user_id' not in session or session.get('role') != 'patient':
        flash('Please login as a patient to access this page.', 'error')
        return redirect('/login')

    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT 
            u.id,
            u.name,
            u.email,
            d.specialization
        FROM users u
        JOIN doctors d ON u.id = d.user_id
        WHERE u.role = 'doctor'
    """)
    doctors = cursor.fetchall()
    conn.close()

    return render_template('doctors.html', doctors=doctors, user_name=session['user_name'])


# -----------------------
# VIEW & BOOK AVAILABLE SLOTS
# -----------------------
@app.route('/book/<int:doctor_id>')
def book_appointment(doctor_id):
    """View available time slots for a specific doctor"""
    if 'user_id' not in session or session.get('role') != 'patient':
        flash('Please login as a patient to access this page.', 'error')
        return redirect('/login')

    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Get doctor details
    cursor.execute("""
        SELECT u.name, d.specialization
        FROM users u
        JOIN doctors d ON u.id = d.user_id
        WHERE u.id = ?
    """, (doctor_id,))
    doctor = cursor.fetchone()
    
    # Get available slots
    cursor.execute(
        "SELECT id, date, time FROM availability WHERE doctor_id=? AND status='available' ORDER BY date, time",
        (doctor_id,)
    )
    slots = cursor.fetchall()
    conn.close()

    if not doctor:
        flash('Doctor not found!', 'error')
        return redirect('/patient/dashboard')

    return render_template('book.html', 
                         slots=slots, 
                         doctor_id=doctor_id,
                         doctor=doctor,
                         user_name=session['user_name'])


# -----------------------
# CONFIRM BOOKING (PREVENT DOUBLE BOOKING)
# -----------------------
@app.route('/confirm_booking', methods=['POST'])
def confirm_booking():
    """Confirm appointment booking"""
    if 'user_id' not in session or session.get('role') != 'patient':
        flash('Please login as a patient to book appointments.', 'error')
        return redirect('/login')

    slot_id = request.form.get('slot_id')
    patient_id = session['user_id']

    if not slot_id:
        flash('Invalid slot selection!', 'error')
        return redirect('/patient/dashboard')

    conn = get_db_connection()
    cursor = conn.cursor()

    # Check if slot is still available
    cursor.execute(
        "SELECT status, doctor_id, date, time FROM availability WHERE id=?",
        (slot_id,)
    )
    slot = cursor.fetchone()

    if not slot:
        conn.close()
        flash('Invalid time slot!', 'error')
        return redirect('/patient/dashboard')

    if slot['status'] != 'available':
        conn.close()
        flash('This slot is already booked!', 'error')
        return redirect('/patient/dashboard')

    try:
        # Create appointment
        cursor.execute(
            "INSERT INTO appointments (patient_id, doctor_id, date, time, status) VALUES (?, ?, ?, ?, ?)",
            (patient_id, slot['doctor_id'], slot['date'], slot['time'], 'confirmed')
        )

        # Update availability status
        cursor.execute(
            "UPDATE availability SET status='booked' WHERE id=?",
            (slot_id,)
        )

        conn.commit()
        conn.close()
        
        flash('Appointment booked successfully!', 'success')
        return redirect('/patient/dashboard')
    except Exception as e:
        conn.close()
        flash(f'Booking failed: {str(e)}', 'error')
        return redirect('/patient/dashboard')


# -----------------------
# CANCEL APPOINTMENT
# -----------------------
@app.route('/cancel_appointment/<int:appointment_id>')
def cancel_appointment(appointment_id):
    """Cancel an appointment"""
    if 'user_id' not in session:
        flash('Please login to cancel appointments.', 'error')
        return redirect('/login')

    user_id = session['user_id']
    role = session['role']

    conn = get_db_connection()
    cursor = conn.cursor()

    # Get appointment details
    cursor.execute(
        "SELECT patient_id, doctor_id, date, time FROM appointments WHERE id=?",
        (appointment_id,)
    )
    appointment = cursor.fetchone()

    if not appointment:
        conn.close()
        flash('Appointment not found!', 'error')
        return redirect(f'/{role}/dashboard')

    # Verify user has permission to cancel
    if role == 'patient' and appointment['patient_id'] != user_id:
        conn.close()
        flash('You cannot cancel this appointment!', 'error')
        return redirect('/patient/dashboard')
    elif role == 'doctor' and appointment['doctor_id'] != user_id:
        conn.close()
        flash('You cannot cancel this appointment!', 'error')
        return redirect('/doctor/dashboard')

    try:
        # Delete appointment
        cursor.execute("DELETE FROM appointments WHERE id=?", (appointment_id,))
        
        # Make slot available again
        cursor.execute(
            "UPDATE availability SET status='available' WHERE doctor_id=? AND date=? AND time=?",
            (appointment['doctor_id'], appointment['date'], appointment['time'])
        )
        
        conn.commit()
        conn.close()
        
        flash('Appointment cancelled successfully!', 'success')
    except Exception as e:
        conn.close()
        flash(f'Cancellation failed: {str(e)}', 'error')

    return redirect(f'/{role}/dashboard')


# -----------------------
# ERROR HANDLERS
# -----------------------
# -----------------------
# ERROR HANDLERS
# -----------------------
@app.errorhandler(404)
def page_not_found(e):
    """Handle 404 errors"""
    return "Page Not Found", 404


@app.errorhandler(500)
def internal_error(e):
    """Handle 500 errors"""
    return "Internal Server Error", 500

# -----------------------
# RUN APP
# -----------------------
if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)