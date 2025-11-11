from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
from models import db, User, Doctor, Patient, Appointment, Treatment, Department, DoctorAvailability
from functools import wraps
from sqlalchemy import distinct
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'hms-secret-key-2024-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///hospital.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Flask-Login setup
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please login to access this page.'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Role-based access control decorator
def admin_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def doctor_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'doctor':
            flash('Access denied. Doctor privileges required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

def patient_required(f):
    @wraps(f)
    @login_required
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'patient':
            flash('Access denied. Patient privileges required.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Initialize database and create admin user
def init_db():
    with app.app_context():
        db.create_all()
        
        # Create admin user if it doesn't exist
        admin = User.query.filter_by(username='admin').first()
        if not admin:
            admin_user = User(
                username='admin',
                email='admin@hospital.com',
                password=generate_password_hash('admin123'),
                role='admin',
                full_name='System Administrator'
            )
            db.session.add(admin_user)
            db.session.commit()
            print("Admin user created: username='admin', password='admin123'")
        
        # Create some default departments if none exist
        if Department.query.count() == 0:
            departments = [
                Department(name='Cardiology', description='Heart and cardiovascular system'),
                Department(name='Neurology', description='Brain and nervous system'),
                Department(name='Pediatrics', description='Medical care for children'),
                Department(name='Orthopedics', description='Bones, joints, and muscles'),
                Department(name='Dermatology', description='Skin, hair, and nails'),
                Department(name='General Medicine', description='General health and wellness')
            ]
            for dept in departments:
                db.session.add(dept)
            db.session.commit()
            print("Default departments created")

# Routes
@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Please fill in all fields.', 'warning')
            return render_template('login.html')
        
        user = User.query.filter_by(username=username).first()
        
        if user and check_password_hash(user.password, password):
            login_user(user, remember=True)
            next_page = request.args.get('next')
            return redirect(next_page) if next_page else redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        full_name = request.form.get('full_name')
        phone = request.form.get('phone')
        address = request.form.get('address')
        date_of_birth = request.form.get('date_of_birth')
        
        # Validation
        if not all([username, email, password, full_name, phone]):
            flash('Please fill in all required fields.', 'warning')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return render_template('register.html')
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'danger')
            return render_template('register.html')
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            return render_template('register.html')
        
        if User.query.filter_by(email=email).first():
            flash('Email already registered.', 'danger')
            return render_template('register.html')
        
        # Create user and patient
        hashed_password = generate_password_hash(password)
        new_user = User(
            username=username,
            email=email,
            password=hashed_password,
            role='patient',
            full_name=full_name
        )
        db.session.add(new_user)
        db.session.flush()
        
        new_patient = Patient(
            user_id=new_user.id,
            phone=phone,
            address=address,
            date_of_birth=datetime.strptime(date_of_birth, '%Y-%m-%d').date() if date_of_birth else None
        )
        db.session.add(new_patient)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.role == 'admin':
        return redirect(url_for('admin_dashboard'))
    elif current_user.role == 'doctor':
        return redirect(url_for('doctor_dashboard'))
    elif current_user.role == 'patient':
        return redirect(url_for('patient_dashboard'))
    return redirect(url_for('index'))

# Admin Routes
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    total_doctors = Doctor.query.count()
    total_patients = Patient.query.count()
    total_appointments = Appointment.query.count()
    upcoming_appointments = Appointment.query.filter(
        Appointment.status == 'Booked',
        Appointment.date >= datetime.now().date()
    ).count()
    
    recent_appointments = Appointment.query.order_by(
        Appointment.date.desc(), Appointment.time.desc()
    ).limit(10).all()
    
    return render_template('admin/dashboard.html',
                         total_doctors=total_doctors,
                         total_patients=total_patients,
                         total_appointments=total_appointments,
                         upcoming_appointments=upcoming_appointments,
                         recent_appointments=recent_appointments)

@app.route('/admin/doctors')
@admin_required
def admin_doctors():
    search = request.args.get('search', '')
    doctors = Doctor.query.join(User).filter(
        User.full_name.contains(search) | Doctor.specialization.contains(search)
    ).all() if search else Doctor.query.all()
    return render_template('admin/doctors.html', doctors=doctors, search=search)

@app.route('/admin/doctors/add', methods=['GET', 'POST'])
@admin_required
def admin_add_doctor():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        full_name = request.form.get('full_name')
        specialization = request.form.get('specialization')
        qualification = request.form.get('qualification')
        experience = request.form.get('experience')
        phone = request.form.get('phone')
        department_id = request.form.get('department_id')
        
        if not all([username, email, password, full_name, specialization]):
            flash('Please fill in all required fields.', 'warning')
            departments = Department.query.all()
            return render_template('admin/add_doctor.html', departments=departments)
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists.', 'danger')
            departments = Department.query.all()
            return render_template('admin/add_doctor.html', departments=departments)
        
        user = User(
            username=username,
            email=email,
            password=generate_password_hash(password),
            role='doctor',
            full_name=full_name
        )
        db.session.add(user)
        db.session.flush()
        
        doctor = Doctor(
            user_id=user.id,
            specialization=specialization,
            qualification=qualification or '',
            experience=int(experience) if experience else 0,
            phone=phone or '',
            department_id=int(department_id) if department_id else None
        )
        db.session.add(doctor)
        db.session.commit()
        
        flash('Doctor added successfully!', 'success')
        return redirect(url_for('admin_doctors'))
    
    departments = Department.query.all()
    return render_template('admin/add_doctor.html', departments=departments)

@app.route('/admin/doctors/<int:doctor_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_edit_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    
    if request.method == 'POST':
        doctor.user.full_name = request.form.get('full_name')
        doctor.user.email = request.form.get('email')
        doctor.specialization = request.form.get('specialization')
        doctor.qualification = request.form.get('qualification')
        doctor.experience = int(request.form.get('experience')) if request.form.get('experience') else 0
        doctor.phone = request.form.get('phone')
        doctor.department_id = int(request.form.get('department_id')) if request.form.get('department_id') else None
        
        password = request.form.get('password')
        if password:
            doctor.user.password = generate_password_hash(password)
        
        db.session.commit()
        flash('Doctor updated successfully!', 'success')
        return redirect(url_for('admin_doctors'))
    
    departments = Department.query.all()
    return render_template('admin/edit_doctor.html', doctor=doctor, departments=departments)

@app.route('/admin/doctors/<int:doctor_id>/delete', methods=['POST'])
@admin_required
def admin_delete_doctor(doctor_id):
    doctor = Doctor.query.get_or_404(doctor_id)
    user = doctor.user
    
    # Check for existing appointments
    appointments = Appointment.query.filter_by(doctor_id=doctor_id).filter(
        Appointment.status != 'Completed'
    ).count()
    
    if appointments > 0:
        flash('Cannot delete doctor with active appointments.', 'danger')
        return redirect(url_for('admin_doctors'))
    
    db.session.delete(doctor)
    db.session.delete(user)
    db.session.commit()
    flash('Doctor deleted successfully!', 'success')
    return redirect(url_for('admin_doctors'))

@app.route('/admin/patients')
@admin_required
def admin_patients():
    search = request.args.get('search', '')
    patients = Patient.query.join(User).filter(
        User.full_name.contains(search) | 
        Patient.phone.contains(search) |
        User.email.contains(search)
    ).all() if search else Patient.query.all()
    return render_template('admin/patients.html', patients=patients, search=search)

@app.route('/admin/patients/<int:patient_id>/edit', methods=['GET', 'POST'])
@admin_required
def admin_edit_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    
    if request.method == 'POST':
        patient.user.full_name = request.form.get('full_name')
        patient.user.email = request.form.get('email')
        patient.phone = request.form.get('phone')
        patient.address = request.form.get('address')
        dob = request.form.get('date_of_birth')
        if dob:
            patient.date_of_birth = datetime.strptime(dob, '%Y-%m-%d').date()
        
        password = request.form.get('password')
        if password:
            patient.user.password = generate_password_hash(password)
        
        db.session.commit()
        flash('Patient updated successfully!', 'success')
        return redirect(url_for('admin_patients'))
    
    return render_template('admin/edit_patient.html', patient=patient)

@app.route('/admin/patients/<int:patient_id>/delete', methods=['POST'])
@admin_required
def admin_delete_patient(patient_id):
    patient = Patient.query.get_or_404(patient_id)
    user = patient.user
    
    # Check for existing appointments
    appointments = Appointment.query.filter_by(patient_id=patient_id).filter(
        Appointment.status != 'Completed'
    ).count()
    
    if appointments > 0:
        flash('Cannot delete patient with active appointments.', 'danger')
        return redirect(url_for('admin_patients'))
    
    db.session.delete(patient)
    db.session.delete(user)
    db.session.commit()
    flash('Patient deleted successfully!', 'success')
    return redirect(url_for('admin_patients'))

@app.route('/admin/appointments')
@admin_required
def admin_appointments():
    status_filter = request.args.get('status', 'all')
    search = request.args.get('search', '')
    
    query = Appointment.query
    
    if status_filter != 'all':
        query = query.filter(Appointment.status == status_filter)
    
    appointments = query.order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    
    # Filter by search term if provided
    if search:
        search_lower = search.lower()
        appointments = [appt for appt in appointments if 
                       search_lower in appt.patient.user.full_name.lower() or 
                       search_lower in appt.doctor.user.full_name.lower()]
    return render_template('admin/appointments.html', appointments=appointments, status_filter=status_filter, search=search)

# Doctor Routes
@app.route('/doctor/dashboard')
@doctor_required
def doctor_dashboard():
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    if not doctor:
        flash('Doctor profile not found.', 'danger')
        return redirect(url_for('logout'))
    
    today = datetime.now().date()
    week_end = today + timedelta(days=7)
    
    upcoming_appointments = Appointment.query.filter_by(doctor_id=doctor.id).filter(
        Appointment.status == 'Booked',
        Appointment.date >= today
    ).order_by(Appointment.date.asc(), Appointment.time.asc()).limit(10).all()
    
    today_appointments = Appointment.query.filter_by(doctor_id=doctor.id).filter(
        Appointment.date == today,
        Appointment.status == 'Booked'
    ).order_by(Appointment.time.asc()).all()
    
    patients_count = db.session.query(distinct(Appointment.patient_id)).filter_by(doctor_id=doctor.id).count()
    
    # Check if doctor has set availability for next 7 days
    availability_count = DoctorAvailability.query.filter(
        DoctorAvailability.doctor_id == doctor.id,
        DoctorAvailability.date >= today,
        DoctorAvailability.date <= week_end
    ).count()
    
    return render_template('doctor/dashboard.html',
                         doctor=doctor,
                         upcoming_appointments=upcoming_appointments,
                         today_appointments=today_appointments,
                         patients_count=patients_count,
                         availability_count=availability_count,
                         has_availability=availability_count > 0)

@app.route('/doctor/appointments')
@doctor_required
def doctor_appointments():
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    status_filter = request.args.get('status', 'all')
    
    query = Appointment.query.filter_by(doctor_id=doctor.id)
    
    if status_filter != 'all':
        query = query.filter(Appointment.status == status_filter)
    
    appointments = query.order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    return render_template('doctor/appointments.html', appointments=appointments, status_filter=status_filter)

@app.route('/doctor/appointments/<int:appointment_id>/complete', methods=['GET', 'POST'])
@doctor_required
def doctor_complete_appointment(appointment_id):
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.doctor_id != doctor.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('doctor_appointments'))
    
    if request.method == 'POST':
        diagnosis = request.form.get('diagnosis')
        prescription = request.form.get('prescription')
        notes = request.form.get('notes')
        
        if not diagnosis:
            flash('Diagnosis is required.', 'warning')
            return render_template('doctor/complete_appointment.html', appointment=appointment)
        
        appointment.status = 'Completed'
        db.session.commit()
        
        # Create or update treatment record
        treatment = Treatment.query.filter_by(appointment_id=appointment_id).first()
        if not treatment:
            treatment = Treatment(appointment_id=appointment_id)
            db.session.add(treatment)
        
        treatment.diagnosis = diagnosis
        treatment.prescription = prescription or ''
        treatment.notes = notes or ''
        treatment.treatment_date = datetime.now()
        
        db.session.commit()
        flash('Appointment marked as completed!', 'success')
        return redirect(url_for('doctor_appointments'))
    
    treatment = Treatment.query.filter_by(appointment_id=appointment_id).first()
    return render_template('doctor/complete_appointment.html', appointment=appointment, treatment=treatment)

@app.route('/doctor/appointments/<int:appointment_id>/cancel', methods=['POST'])
@doctor_required
def doctor_cancel_appointment(appointment_id):
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.doctor_id != doctor.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('doctor_appointments'))
    
    appointment.status = 'Cancelled'
    db.session.commit()
    flash('Appointment cancelled.', 'info')
    return redirect(url_for('doctor_appointments'))

@app.route('/doctor/availability', methods=['GET', 'POST'])
@doctor_required
def doctor_availability():
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    
    if request.method == 'POST':
        # Clear existing availability for next 7 days
        start_date = datetime.now().date()
        end_date = start_date + timedelta(days=7)
        
        # Delete existing availability for the next 7 days
        DoctorAvailability.query.filter(
            DoctorAvailability.doctor_id == doctor.id,
            DoctorAvailability.date >= start_date,
            DoctorAvailability.date <= end_date
        ).delete(synchronize_session=False)
        
        # Add new availability
        for day in range(7):
            date = start_date + timedelta(days=day)
            available = request.form.get(f'available_{day}') == 'on'
            start_time = request.form.get(f'start_time_{day}')
            end_time = request.form.get(f'end_time_{day}')
            
            if available and start_time and end_time:
                try:
                    # Validate that end time is after start time
                    start_time_obj = datetime.strptime(start_time, '%H:%M').time()
                    end_time_obj = datetime.strptime(end_time, '%H:%M').time()
                    
                    if end_time_obj <= start_time_obj:
                        flash(f'End time must be after start time for {date.strftime("%B %d")}.', 'danger')
                        continue
                    
                    availability = DoctorAvailability(
                        doctor_id=doctor.id,
                        date=date,
                        start_time=start_time_obj,
                        end_time=end_time_obj
                    )
                    db.session.add(availability)
                except ValueError as e:
                    flash(f'Invalid time format for {date.strftime("%B %d")}.', 'danger')
                    continue
        
        db.session.commit()
        flash('Availability updated successfully!', 'success')
        return redirect(url_for('doctor_availability'))
    
    # Get availability for next 7 days
    start_date = datetime.now().date()
    availability_list = []
    for day in range(7):
        date = start_date + timedelta(days=day)
        avail = DoctorAvailability.query.filter_by(doctor_id=doctor.id, date=date).first()
        availability_list.append({'date': date, 'availability': avail})
    
    return render_template('doctor/availability.html', availability_list=availability_list)

@app.route('/doctor/patients')
@doctor_required
def doctor_patients():
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    
    # Get distinct patients who have appointments with this doctor
    patient_ids = db.session.query(distinct(Appointment.patient_id)).filter_by(doctor_id=doctor.id).all()
    patient_ids = [pid[0] for pid in patient_ids]
    patients = Patient.query.filter(Patient.id.in_(patient_ids)).all() if patient_ids else []
    
    return render_template('doctor/patients.html', patients=patients)

@app.route('/doctor/patients/<int:patient_id>/history')
@doctor_required
def doctor_patient_history(patient_id):
    doctor = Doctor.query.filter_by(user_id=current_user.id).first()
    patient = Patient.query.get_or_404(patient_id)
    
    # Get all appointments and treatments for this patient with this doctor
    appointments = Appointment.query.filter_by(
        doctor_id=doctor.id,
        patient_id=patient_id
    ).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    
    return render_template('doctor/patient_history.html', patient=patient, appointments=appointments)

# Patient Routes
@app.route('/patient/dashboard')
@patient_required
def patient_dashboard():
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    if not patient:
        flash('Patient profile not found.', 'danger')
        return redirect(url_for('logout'))
    
    departments = Department.query.all()
    
    # Get upcoming appointments
    upcoming_appointments = Appointment.query.filter_by(patient_id=patient.id).filter(
        Appointment.status == 'Booked',
        Appointment.date >= datetime.now().date()
    ).order_by(Appointment.date.asc(), Appointment.time.asc()).all()
    
    # Get past appointments
    past_appointments = Appointment.query.filter_by(patient_id=patient.id).filter(
        Appointment.status == 'Completed'
    ).order_by(Appointment.date.desc(), Appointment.time.desc()).limit(5).all()
    
    return render_template('patient/dashboard.html',
                         patient=patient,
                         departments=departments,
                         upcoming_appointments=upcoming_appointments,
                         past_appointments=past_appointments)

@app.route('/patient/doctors')
@patient_required
def patient_doctors():
    search = request.args.get('search', '')
    specialization = request.args.get('specialization', '')
    
    query = Doctor.query.join(User)
    
    if search:
        query = query.filter(User.full_name.contains(search))
    
    if specialization:
        query = query.filter(Doctor.specialization.contains(specialization))
    
    doctors = query.all()
    departments = Department.query.all()
    
    # Get availability for next 7 days for each doctor
    start_date = datetime.now().date()
    doctors_with_availability = []
    for doctor in doctors:
        availability = DoctorAvailability.query.filter_by(doctor_id=doctor.id).filter(
            DoctorAvailability.date >= start_date,
            DoctorAvailability.date <= start_date + timedelta(days=7)
        ).all()
        doctors_with_availability.append({'doctor': doctor, 'availability': availability})
    
    return render_template('patient/doctors.html',
                         doctors_with_availability=doctors_with_availability,
                         departments=departments,
                         search=search,
                         specialization=specialization)

@app.route('/patient/doctors/<int:doctor_id>/book', methods=['GET', 'POST'])
@patient_required
def patient_book_appointment(doctor_id):
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    doctor = Doctor.query.get_or_404(doctor_id)
    
    if request.method == 'POST':
        date_str = request.form.get('date')
        time_str = request.form.get('time')
        reason = request.form.get('reason', '')
        
        if not date_str or not time_str:
            flash('Please select date and time.', 'warning')
            return redirect(url_for('patient_book_appointment', doctor_id=doctor_id))
        
        try:
            appointment_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            appointment_time = datetime.strptime(time_str, '%H:%M').time()
        except ValueError:
            flash('Invalid date or time format.', 'danger')
            return redirect(url_for('patient_book_appointment', doctor_id=doctor_id))
        
        # Check if date is in the past
        if appointment_date < datetime.now().date():
            flash('Cannot book appointment in the past.', 'danger')
            return redirect(url_for('patient_book_appointment', doctor_id=doctor_id))
        
        # Check if doctor is available at this time
        availability = DoctorAvailability.query.filter_by(
            doctor_id=doctor_id,
            date=appointment_date
        ).first()
        
        if not availability:
            flash('Doctor is not available on this date.', 'danger')
            return redirect(url_for('patient_book_appointment', doctor_id=doctor_id))
        
        if not (availability.start_time <= appointment_time <= availability.end_time):
            flash('Selected time is outside doctor\'s availability.', 'danger')
            return redirect(url_for('patient_book_appointment', doctor_id=doctor_id))
        
        # Check for conflicting appointments
        conflicting = Appointment.query.filter_by(
            doctor_id=doctor_id,
            date=appointment_date,
            time=appointment_time,
            status='Booked'
        ).first()
        
        if conflicting:
            flash('This time slot is already booked. Please choose another time.', 'danger')
            return redirect(url_for('patient_book_appointment', doctor_id=doctor_id))
        
        # Check if patient already has an appointment at this time
        patient_conflict = Appointment.query.filter_by(
            patient_id=patient.id,
            date=appointment_date,
            time=appointment_time,
            status='Booked'
        ).first()
        
        if patient_conflict:
            flash('You already have an appointment at this time.', 'danger')
            return redirect(url_for('patient_book_appointment', doctor_id=doctor_id))
        
        # Create appointment
        appointment = Appointment(
            patient_id=patient.id,
            doctor_id=doctor_id,
            date=appointment_date,
            time=appointment_time,
            reason=reason,
            status='Booked'
        )
        db.session.add(appointment)
        db.session.commit()
        
        flash('Appointment booked successfully!', 'success')
        return redirect(url_for('patient_appointments'))
    
    # Get available dates and times
    start_date = datetime.now().date()
    end_date = start_date + timedelta(days=7)
    
    availability = DoctorAvailability.query.filter(
        DoctorAvailability.doctor_id == doctor_id,
        DoctorAvailability.date >= start_date,
        DoctorAvailability.date <= end_date
    ).order_by(DoctorAvailability.date.asc()).all()
    
    # Get booked appointments for this doctor
    booked_appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.status == 'Booked',
        Appointment.date >= start_date
    ).all()
    
    booked_slots = {(app.date, app.time) for app in booked_appointments}
    
    return render_template('patient/book_appointment.html',
                         doctor=doctor,
                         availability=availability,
                         booked_slots=booked_slots)

@app.route('/patient/appointments')
@patient_required
def patient_appointments():
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    status_filter = request.args.get('status', 'all')
    
    query = Appointment.query.filter_by(patient_id=patient.id)
    
    if status_filter != 'all':
        query = query.filter(Appointment.status == status_filter)
    
    appointments = query.order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    return render_template('patient/appointments.html', appointments=appointments, status_filter=status_filter)

@app.route('/patient/appointments/<int:appointment_id>/cancel', methods=['POST'])
@patient_required
def patient_cancel_appointment(appointment_id):
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    appointment = Appointment.query.get_or_404(appointment_id)
    
    if appointment.patient_id != patient.id:
        flash('Unauthorized access.', 'danger')
        return redirect(url_for('patient_appointments'))
    
    if appointment.status != 'Booked':
        flash('Only booked appointments can be cancelled.', 'warning')
        return redirect(url_for('patient_appointments'))
    
    appointment.status = 'Cancelled'
    db.session.commit()
    flash('Appointment cancelled successfully!', 'success')
    return redirect(url_for('patient_appointments'))

@app.route('/patient/history')
@patient_required
def patient_history():
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    
    completed_appointments = Appointment.query.filter_by(
        patient_id=patient.id,
        status='Completed'
    ).order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    
    return render_template('patient/history.html', appointments=completed_appointments)

@app.route('/patient/profile', methods=['GET', 'POST'])
@patient_required
def patient_profile():
    patient = Patient.query.filter_by(user_id=current_user.id).first()
    
    if request.method == 'POST':
        patient.user.full_name = request.form.get('full_name')
        patient.user.email = request.form.get('email')
        patient.phone = request.form.get('phone')
        patient.address = request.form.get('address')
        dob = request.form.get('date_of_birth')
        if dob:
            patient.date_of_birth = datetime.strptime(dob, '%Y-%m-%d').date()
        
        password = request.form.get('password')
        if password:
            patient.user.password = generate_password_hash(password)
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('patient_profile'))
    
    return render_template('patient/profile.html', patient=patient)

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)

