from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User

# For storing registered users
class UserProfile(models.Model):
    # User authentication fields
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True)
    
    # Student Details
    name = models.CharField(max_length=100, verbose_name="Student Name", default="Student")
    std_id = models.CharField(max_length=50, unique=True, verbose_name="Student ID", default="STD0001")
    
    # Academic Information
    DEPARTMENT_CHOICES = [
        ('CSE', 'Computer Science Engineering'),
        ('IT', 'Information Technology'),
        ('ECE', 'Electronics and Communication Engineering'),
        ('EEE', 'Electrical and Electronics Engineering'),
        ('MECH', 'Mechanical Engineering'),
    ]
    department = models.CharField(max_length=10, choices=DEPARTMENT_CHOICES, default="CSE")
    
    COURSE_CHOICES = [
        ('B.Tech', 'Bachelor of Technology'),
        ('M.Tech', 'Master of Technology'),
        ('BCA', 'Bachelor of Computer Applications'),
        ('MCA', 'Master of Computer Applications'),
    ]
    course = models.CharField(max_length=10, choices=COURSE_CHOICES, default="B.Tech")
    
    YEAR_CHOICES = [
        ('1', '1st Year'),
        ('2', '2nd Year'),
        ('3', '3rd Year'),
        ('4', '4th Year'),
    ]
    year = models.CharField(max_length=5, choices=YEAR_CHOICES, default="1")
    
    SEMESTER_CHOICES = [
        ('1', '1st Semester'),
        ('2', '2nd Semester'),
        ('3', '3rd Semester'),
        ('4', '4th Semester'),
        ('5', '5th Semester'),
        ('6', '6th Semester'),
        ('7', '7th Semester'),
        ('8', '8th Semester'),
    ]
    semester = models.CharField(max_length=5, choices=SEMESTER_CHOICES, default="1")
    
    # Class Information
    DIVISION_CHOICES = [
        ('Morning', 'Morning'),
        ('Afternoon', 'Afternoon'),
        ('Evening', 'Evening'),
    ]
    class_division = models.CharField(max_length=20, choices=DIVISION_CHOICES, verbose_name="Class Division", default="Morning")
    roll_no = models.CharField(max_length=20, verbose_name="Roll Number", default="1")
    
    GENDER_CHOICES = [
        ('Male', 'Male'),
        ('Female', 'Female'),
        ('Other', 'Other'),
    ]
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default="Male")
    dob = models.DateField(verbose_name="Date of Birth", default=timezone.now)
    
    # Contact Information
    email = models.EmailField(max_length=100, default="student@example.com")
    mobile = models.CharField(max_length=15, verbose_name="Mobile Number", default="1234567890")
    address = models.TextField(max_length=200, default="Solapur")
    tutor_name = models.CharField(max_length=100, blank=True, null=True, verbose_name="Tutor Name", default="")
    
    # Face Recognition
    face_image = models.ImageField(upload_to='face_images/', blank=True, null=True, default='face_images/default.jpg')
    has_photo = models.BooleanField(default=False, verbose_name="Has Photo Sample")
    
    # Timestamps
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(default=timezone.now)

    class Meta:
        verbose_name = "Student Profile"
        verbose_name_plural = "Student Profiles"

    def __str__(self):
        return f"{self.name} ({self.std_id})"


class Attendance(models.Model):
    user = models.ForeignKey(UserProfile, on_delete=models.CASCADE)
    face_image = models.ImageField(upload_to='faces/', default='default_face.jpg')
    timestamp = models.DateTimeField(auto_now_add=True)
    
    # New fields for check-in and check-out
    ATTENDANCE_TYPE_CHOICES = [
        ('check_in', 'Check In'),
        ('check_out', 'Check Out'),
    ]
    attendance_type = models.CharField(max_length=10, choices=ATTENDANCE_TYPE_CHOICES, default='check_in')
    
    class Meta:
        verbose_name = "Attendance Record"
        verbose_name_plural = "Attendance Records"

    def __str__(self):
        return f"{self.user.name} - {self.attendance_type} at {self.timestamp}"