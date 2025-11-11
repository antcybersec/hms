# Hospital Management System

A comprehensive web application for managing hospital operations, built with Flask, SQLite, and Bootstrap.

## Features

### Admin Features
- Dashboard with statistics (doctors, patients, appointments)
- Add, update, and delete doctor profiles
- Manage patient records
- View and manage all appointments
- Search functionality for doctors and patients

### Doctor Features
- Dashboard showing upcoming appointments
- View and manage assigned appointments
- Mark appointments as completed with diagnosis and treatment notes
- Set availability for the next 7 days
- View patient history and treatment records

### Patient Features
- Register and login
- Search for doctors by specialization
- View doctor availability
- Book, reschedule, and cancel appointments
- View appointment history and treatment details
- Update profile information

## Technology Stack

- **Backend**: Flask (Python)
- **Frontend**: Jinja2 templates, HTML, CSS, Bootstrap 5
- **Database**: SQLite
- **Authentication**: Flask-Login

## Installation

1. Clone the repository or extract the project files

2. Install the required dependencies:
```bash
pip install -r requirements.txt
```

3. Run the application:
```bash
python app.py
```

4. Open your browser and navigate to:
```
http://localhost:5000
```

## Default Credentials

**Admin Account:**
- Username: `admin`
- Password: `admin123`

## Database

The database is created automatically when you run the application for the first time. The following tables are created:
- users
- doctors
- patients
- departments
- appointments
- treatments
- doctor_availability

## Project Structure

```
monish/
├── app.py                 # Main application file
├── models.py             # Database models
├── requirements.txt      # Python dependencies
├── README.md            # Project documentation
├── templates/           # HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── admin/          # Admin templates
│   ├── doctor/         # Doctor templates
│   └── patient/        # Patient templates
└── static/             # Static files
    └── css/
        └── style.css
```

## Key Functionalities

1. **Appointment Management**: Prevent multiple appointments at the same time for the same doctor
2. **Status Updates**: Dynamic appointment status (Booked → Completed → Cancelled)
3. **Treatment History**: Store and view complete treatment records
4. **Availability Management**: Doctors can set their availability for the next 7 days
5. **Search**: Search for doctors, patients, and specializations

## Usage

1. **As Admin**: Login with admin credentials to manage doctors, patients, and appointments
2. **As Doctor**: Admin must create doctor accounts first. Doctors can then login to manage appointments and patient records
3. **As Patient**: Register as a new patient, then login to book appointments and view medical history

## Notes

- The database file (`hospital.db`) will be created automatically in the project root directory
- All passwords are hashed using Werkzeug's password hashing
- The application includes form validation on both frontend and backend
- Responsive design works on desktop and mobile devices

## Development

To run in development mode:
```bash
python app.py
```

The application will run in debug mode on `http://localhost:5000`

## License

This project is created for educational purposes.

