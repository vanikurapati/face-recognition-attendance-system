# 🎓 Django Face Recognition Attendance System

A comprehensive attendance management system built with Django that uses face recognition technology to automate student attendance tracking.

## 🌟 Features

### Core Functionality
- **Face Recognition Attendance**: Automatic attendance marking using advanced face recognition
- **User Registration**: Complete student profile management with face capture
- **Real-time Camera Feed**: Live video streaming for face detection
- **Multi-role Access**: Separate dashboards for students and administrators
- **Attendance Analytics**: Detailed charts and statistics
- **Data Export**: Export attendance data to CSV and Excel formats

### Student Features
- **Self Registration**: Students can register with their details and face photo
- **Personal Dashboard**: View individual attendance history and statistics
- **Attendance Charts**: Visual representation of attendance patterns
- **Profile Management**: Update personal information

### Admin Features
- **Admin Dashboard**: Comprehensive overview of system statistics
- **Student Management**: Add, edit, and delete student profiles
- **Attendance Monitoring**: Track attendance patterns across all students
- **Report Generation**: Generate detailed attendance reports
- **Data Export**: Export data in multiple formats (CSV, Excel)
- **System Settings**: Configure system parameters

### Technical Features
- **Secure Authentication**: Django's built-in user authentication
- **Face Recognition**: Uses dlib and OpenCV for accurate face detection
- **Real-time Processing**: Optimized camera feed processing
- **Responsive Design**: Mobile-friendly interface
- **Database Management**: SQLite database for data persistence

## 🏗️ Architecture

### Technology Stack
- **Backend**: Django 4.2.27
- **Frontend**: HTML5, CSS3, JavaScript
- **Database**: SQLite3
- **Computer Vision**: OpenCV, face_recognition, dlib
- **Data Processing**: NumPy, Pandas (via exports)
- **Date/Time**: Arrow library
- **File Processing**: xlwt for Excel exports

### Project Structure
```
attendance_system/
├── attendance_system/          # Django project configuration
│   ├── settings.py            # Project settings
│   ├── urls.py               # Main URL routing
│   └── wsgi.py               # WSGI configuration
├── face_detect/              # Main Django app
│   ├── models.py             # Database models
│   ├── views.py              # Main application logic
│   ├── templates/            # HTML templates
│   └── static/               # Static files
├── media/                    # User uploaded files
├── faces/                    # Captured face images
├── static/                   # Static assets
├── requirements.txt          # Python dependencies
├── manage.py                 # Django management script
└── db.sqlite3               # SQLite database
```

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- pip package manager
- Git (for cloning)

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd attendance_system
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Face Recognition Setup** (Important!)
   
   The face_recognition package requires special setup:
   
   **Option A: Visual Studio Build Tools**
   ```bash
   # Install Visual Studio Build Tools with C++ workload
   pip install face_recognition
   ```
   
   **Option B: Pre-compiled wheels (Recommended)**
   ```bash
   pip install cmake
   pip install face_recognition
   ```

4. **Run database migrations**
   ```bash
   python manage.py migrate
   ```

5. **Create superuser (optional)**
   ```bash
   python manage.py createsuperuser
   ```

6. **Start the development server**
   ```bash
   python manage.py runserver
   ```

7. **Access the application**
   - Main application: http://127.0.0.1:8000
   - Admin panel: http://127.0.0.1:8000/admin/

## 📱 Usage Guide

### For Students
1. **Registration**: Visit `/register/` to create an account
2. **Face Capture**: Upload or capture your photo during registration
3. **Mark Attendance**: Go to `/attendance/` to mark attendance using face recognition
4. **View Dashboard**: Access `/student-dashboard/` to view attendance history

### For Administrators
1. **Admin Login**: Use superuser credentials or create admin account
2. **Dashboard**: View system overview at `/admin-dashboard/`
3. **Manage Students**: Add/edit students at `/admin-students/`
4. **View Reports**: Generate reports at `/admin-reports/`
5. **Export Data**: Use export options for CSV/Excel downloads

## 🔧 Configuration

### Camera Settings
- Default camera: 0 (built-in webcam)
- Resolution: 640x480
- FPS: 30
- Buffer size: 1 (for minimal latency)

### Face Recognition Parameters
- Face detection model: HOG
- Recognition tolerance: 0.6 (adjustable)
- Frame processing: Every 3rd frame for optimization

### Database Settings
- Default: SQLite3
- Timezone: Asia/Kolkata
- Debug mode: Enabled (development)

## 📊 Data Models

### UserProfile Model
- **Authentication**: Linked to Django User model
- **Academic Info**: Department, course, year, semester
- **Personal Details**: Name, ID, contact information
- **Face Data**: Stored face image for recognition

### Attendance Model
- **User Reference**: Links to UserProfile
- **Timestamp**: Automatic timestamp for attendance
- **Type**: Check-in/Check-out support
- **Face Image**: Captured face at attendance time

## 🔒 Security Features

- **CSRF Protection**: Django's built-in CSRF middleware
- **Authentication**: Secure user login/logout system
- **Authorization**: Role-based access control
- **Input Validation**: Form validation and sanitization
- **Session Management**: Secure session handling

## 🚀 Performance Optimizations

- **Camera Pre-warming**: Faster camera initialization
- **Frame Skipping**: Process every 3rd frame for better performance
- **Image Compression**: JPEG compression for faster streaming
- **Caching**: Face encoding caching for faster recognition
- **Database Optimization**: Efficient queries with indexing

## 🐛 Troubleshooting

### Common Issues

1. **Camera Not Working**
   - Check if camera is being used by another application
   - Ensure camera drivers are installed
   - Try restarting the application

2. **Face Recognition Not Working**
   - Ensure proper lighting conditions
   - Check if face_recognition is properly installed
   - Verify face images are clear and properly captured

3. **Module Import Errors**
   - Install missing dependencies: `pip install -r requirements.txt`
   - Check Python version compatibility
   - Verify virtual environment is activated

### Known Limitations
- Face recognition accuracy depends on lighting conditions
- Multiple faces in frame may cause recognition issues
- Requires stable internet connection for initial setup

## 🔄 Updates and Maintenance

### Regular Tasks
- **Database Backups**: Regularly backup `db.sqlite3`
- **Log Monitoring**: Check Django logs for errors
- **Dependency Updates**: Keep packages updated
- **Face Data Management**: Clean up old face images

### Feature Updates
- **Improved Recognition**: Regularly update face recognition models
- **UI Enhancements**: Continuously improve user interface
- **Performance**: Optimize camera processing and database queries
- **Security**: Regular security updates and patches

## 📄 License

This project is open-source and available under the MIT License.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for:
- Bug fixes
- Feature enhancements
- Documentation improvements
- Performance optimizations

## 📞 Support

For support and questions:
- Check the troubleshooting section
- Review the installation guide
- Open an issue on the repository
- Contact the development team

---

**Note**: This system is designed for educational purposes and should be used in compliance with privacy laws and regulations regarding biometric data collection and storage.
