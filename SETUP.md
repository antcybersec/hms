# Setup Instructions

## Prerequisites
- Python 3.7 or higher
- pip (Python package manager)

## Installation Steps

1. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Application**
   ```bash
   python app.py
   ```

3. **Access the Application**
   - Open your browser and go to: `http://localhost:5000`
   - The database will be created automatically on first run
   - Default admin account will be created:
     - Username: `admin`
     - Password: `admin123`

## First Time Setup

1. **Login as Admin**
   - Use the default admin credentials to login
   - You can now add doctors and manage the system

2. **Create Doctor Accounts**
   - Go to "Doctors" → "Add Doctor"
   - Fill in doctor details
   - Doctors can then login and set their availability

3. **Patient Registration**
   - Patients can register themselves from the registration page
   - After registration, they can login and book appointments

## Database

- The database file `hospital.db` will be created in the project root
- All tables are created programmatically when you first run the app
- Default departments are created automatically:
  - Cardiology
  - Neurology
  - Pediatrics
  - Orthopedics
  - Dermatology
  - General Medicine

## Troubleshooting

- If you get import errors, make sure all dependencies are installed
- If the database doesn't create, check file permissions in the project directory
- If you see SQLAlchemy errors, delete `hospital.db` and restart the app

## Development

To run in development mode with auto-reload:
```bash
python app.py
```
The app runs in debug mode by default.

