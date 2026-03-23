import base64
import re
import csv
import xlwt
import io
import json
from datetime import datetime, timedelta
from arrow import now
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
import cv2
import os
import face_recognition
import numpy as np
from django.http import StreamingHttpResponse, HttpResponse
from django.http import JsonResponse
from .models import Attendance
from datetime import datetime
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET
from django.utils.crypto import get_random_string
from django.utils import timezone
from .models import UserProfile, Attendance
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from datetime import datetime
from django.views.decorators.http import require_POST
from django.db.models import Count
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.decorators import login_required
from django.conf import settings


recognized_name = "Unknown" 
# At the top of views.py
webcam_active = True
# Initialize cap as None first, will be properly initialized in gen_frames
cap = None

# Flag to track if camera has been pre-warmed
camera_pre_warmed = False

# Function to pre-warm the camera for faster access later
def pre_warm_camera():
    global cap, camera_pre_warmed
    
    if camera_pre_warmed:
        return
    
    try:
        print("[INFO] Pre-warming camera for faster access...")
        # Initialize camera with optimized settings
        if cap is not None:
            cap.release()
            
        cap = cv2.VideoCapture(0)
        
        # Apply optimized settings
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Read a test frame to ensure camera is ready
        if cap.isOpened():
            ret, _ = cap.read()
            if ret:
                print("[INFO] Camera pre-warming successful")
                camera_pre_warmed = True
            else:
                print("[WARNING] Camera opened but couldn't read frame during pre-warming")
        else:
            print("[WARNING] Failed to open camera during pre-warming")
            
    except Exception as e:
        print(f"[ERROR] Error during camera pre-warming: {e}")

# We no longer pre-warm the camera automatically since we only want to use it for specific pages
# pre_warm_camera()

def home(request):
    return render(request, 'home.html')


def login_view(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, 'Login successful!')
            # Redirect admin users to the admin dashboard
            if user.is_staff or user.is_superuser:
                return redirect('admin_dashboard')
            else:
                return redirect('home')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'login.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


@login_required(login_url='login')
def attendance(request):
    # Store the current user's ID for face recognition
    global current_user_id
    current_user_id = request.user.userprofile.id
    print(f"[INFO] Setting current user ID to: {current_user_id} ({request.user.userprofile.name})")
    return render(request, 'attendance.html')


@login_required(login_url='login')
def reports(request):
    users = UserProfile.objects.all()
    data = []

    for user in users:
        attendance_count = Attendance.objects.filter(user=user).count()
        latest_attendance = Attendance.objects.filter(user=user).order_by('-timestamp').first()
        
        data.append({
            'id': user.id,
            'name': user.name,
            'registered': bool(user.face_image),
            'attendance_count': attendance_count,
            'last_seen': latest_attendance.timestamp.strftime('%Y-%m-%d %H:%M:%S') if latest_attendance else "Never"
        })

    return render(request, 'reports.html', {'user_data': data})


# Initialize the camera

def gen_frames():
    global face_position, recognized_name, cap, camera_pre_warmed, current_user_id
    
    try:
        # Check if we need to initialize the camera
        if cap is None or not cap.isOpened():
            if camera_pre_warmed:
                print("[INFO] Using pre-warmed camera")
            else:
                # If camera wasn't pre-warmed, initialize it now
                if cap is not None:
                    cap.release()
                    print("[INFO] Released existing camera")
                
                print("[INFO] Initializing camera...")
                # Use direct initialization with optimized parameters
                cap = cv2.VideoCapture(0)
                
                # Set buffer size to minimum for faster startup
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
                
                # Set lower resolution for faster processing
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
                
                # Set FPS to 30 for better performance
                cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Check if camera opened successfully
        if not cap.isOpened():
            print("[ERROR] Camera failed to open with default settings")
            # Try alternative approach
            cap = cv2.VideoCapture(0)
            time.sleep(1)
            
            if not cap.isOpened():
                print("[ERROR] Camera failed to open with all attempts")
                return
    except Exception as e:
        print(f"[ERROR] Exception during camera initialization: {e}")
        return
    
    # Cache for known face encodings to avoid reloading for every frame
    known_face_encodings = []
    known_face_names = []
    known_face_ids = []
    
    # Load all registered faces once
    print("[INFO] Loading registered faces...")
    users = UserProfile.objects.all()
    print(f"[INFO] Found {users.count()} users in database")
    
    for user in users:
        print(f"[INFO] Processing user: {user.name} (ID: {user.id})")
        if user.face_image:
            print(f"[INFO] User has face image: {user.face_image}")
            try:
                # Get the absolute path to the image
                if hasattr(user.face_image, 'path') and os.path.exists(user.face_image.path):
                    image_path = user.face_image.path
                    print(f"[INFO] Image path: {image_path}")
                    
                    # Load the image and detect faces
                    known_image = face_recognition.load_image_file(image_path)
                    print(f"[INFO] Image loaded, shape: {known_image.shape}")
                    
                    # Detect faces in the image
                    face_locations = face_recognition.face_locations(known_image)
                    print(f"[INFO] Detected {len(face_locations)} faces in image")
                    
                    if face_locations:
                        # Get face encodings
                        face_encodings = face_recognition.face_encodings(known_image, face_locations)
                        if face_encodings:
                            known_face_encodings.append(face_encodings[0])
                            known_face_names.append(user.name)
                            known_face_ids.append(user.id)
                            print(f"[SUCCESS] Successfully loaded face for {user.name}")
                        else:
                            print(f"[WARNING] No face encodings found for {user.name}")
                    else:
                        print(f"[WARNING] No faces detected in image for {user.name}")
                else:
                    print(f"[ERROR] Image file not found for {user.name}")
            except Exception as e:
                print(f"[ERROR] Error loading face for {user.name}: {e}")
        else:
            print(f"[WARNING] No face image for user {user.name}")
    
    print(f"[INFO] Loaded {len(known_face_encodings)} face encodings for recognition")
    
    # Counter to reduce face recognition frequency
    frame_count = 0
    
    # Last detected face location to use when skipping recognition
    last_face_location = None

    while True:
        success, frame = cap.read()
        if not success:
            print("[ERROR] Failed to grab frame")
            break
        else:
            # Only process every 3rd frame for face detection
            process_this_frame = frame_count % 3 == 0
            frame_count += 1
            
            if process_this_frame:
                try:
                    # Resize frame to 1/4 size for faster face recognition processing
                    small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
                    
                    # Convert to RGB for face_recognition
                    rgb_small_frame = small_frame[:, :, ::-1]
                    
                    # Find all faces in the current frame
                    face_locations = face_recognition.face_locations(rgb_small_frame, model="hog")
                    
                    if face_locations:
                        # Scale back up face locations since we detected on scaled image
                        last_face_location = [(top * 4, right * 4, bottom * 4, left * 4) 
                                              for top, right, bottom, left in face_locations]
                        
                        # Get face encodings for recognition
                        face_encodings = face_recognition.face_encodings(rgb_small_frame, face_locations)
                        
                        # Update recognized name
                        current_name = "Unknown"
                        
                        if face_encodings and known_face_encodings:  # Only try to recognize if we have registered faces
                            # Check if we have a logged-in user to prioritize
                            if current_user_id is not None:
                                # Find the index of the current user in the known faces
                                current_user_indices = [i for i, user_id in enumerate(known_face_ids) if user_id == current_user_id]
                                
                                if current_user_indices:
                                    current_user_index = current_user_indices[0]
                                    current_user_name = known_face_names[current_user_index]
                                    print(f"[INFO] Prioritizing recognition for logged-in user: {current_user_name} (ID: {current_user_id})")
                                    
                                    # First, check if the face matches the logged-in user with a more lenient tolerance
                                    current_user_match = face_recognition.compare_faces(
                                        [known_face_encodings[current_user_index]], 
                                        face_encodings[0], 
                                        tolerance=0.65  # More lenient for the logged-in user
                                    )[0]
                                    
                                    if current_user_match:
                                        current_name = current_user_name
                                        print(f"[INFO] Face recognized as logged-in user: {current_name}")
                                    else:
                                        # Calculate distance to the logged-in user's face
                                        user_distance = face_recognition.face_distance(
                                            [known_face_encodings[current_user_index]], 
                                            face_encodings[0]
                                        )[0]
                                        
                                        # If it's close enough to the logged-in user, still recognize as them
                                        if user_distance < 0.65:  # More lenient threshold for logged-in user
                                            current_name = current_user_name
                                            print(f"[INFO] Face recognized as logged-in user by distance: {current_name} (distance: {user_distance})")
                                        else:
                                            # If not the logged-in user, mark as Unknown regardless of other matches
                                            # This ensures only the logged-in user can mark attendance
                                            current_name = "Unknown"
                                            print(f"[INFO] Face does not match logged-in user (distance: {user_distance}), marking as Unknown")
                                else:
                                    # Logged-in user not found in known faces (shouldn't happen)
                                    print(f"[WARNING] Logged-in user ID {current_user_id} not found in known faces")
                                    current_name = "Unknown"
                            else:
                                # No logged-in user specified, fall back to regular recognition
                                # Compare the face with known faces
                                matches = face_recognition.compare_faces(known_face_encodings, face_encodings[0], tolerance=0.6)
                                
                                # Calculate face distances for better matching
                                if True in matches:
                                    # Use the first match
                                    first_match_index = matches.index(True)
                                    current_name = known_face_names[first_match_index]
                                    print(f"[INFO] Face recognized as: {current_name}")
                                else:
                                    # If no exact match, use the closest match if it's close enough
                                    face_distances = face_recognition.face_distance(known_face_encodings, face_encodings[0])
                                    best_match_index = np.argmin(face_distances)
                                    if face_distances[best_match_index] < 0.6:  # Threshold for a good match
                                        current_name = known_face_names[best_match_index]
                                        print(f"[INFO] Face recognized by distance as: {current_name} (distance: {face_distances[best_match_index]})")
                                    else:
                                        print(f"[INFO] Unknown face detected, best distance: {face_distances[best_match_index]}")
                                        current_name = "Unknown"
                        else:
                            print("[WARNING] No face encodings available for comparison")
                        
                        # Update the global recognized name
                        recognized_name = current_name
                        
                        # Update face position with the first face
                        top, right, bottom, left = last_face_location[0]
                        face_position = {
                            "top": top,
                            "right": right,
                            "bottom": bottom,
                            "left": left,
                            "detected": True
                        }
                    else:
                        last_face_location = None
                        face_position["detected"] = False
                        recognized_name = "Unknown"
                        print("[INFO] No faces detected in frame")
                except Exception as e:
                    print(f"[ERROR] Error in face recognition: {e}")
                    last_face_location = None
                    face_position["detected"] = False
                    recognized_name = "Unknown"
            
            # Draw face box and name if we have a face location
            if last_face_location:
                for top, right, bottom, left in last_face_location:
                    # Draw rectangle around the face
                    cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
                    
                    # Display the name with a more prominent style
                    # Add a background rectangle for better visibility
                    text_size = cv2.getTextSize(recognized_name, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 2)[0]
                    cv2.rectangle(frame, 
                                (left, top - 35), 
                                (left + text_size[0] + 10, top - 5), 
                                (0, 0, 0), 
                                -1)
                    # Display name with larger font and better position
                    cv2.putText(frame, 
                                recognized_name, 
                                (left + 5, top - 10), 
                                cv2.FONT_HERSHEY_SIMPLEX, 
                                1.0, (0, 255, 0), 2)
            
            # Encode the frame with JPEG compression quality set to 70% (lower for faster streaming)
            encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 70]
            ret, buffer = cv2.imencode('.jpg', frame, encode_param)
            frame = buffer.tobytes()
            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')

    cap.release()


def video_feed(request):
    # Check if the request is coming from attendance or register page
    referer = request.META.get('HTTP_REFERER', '')
    
    # Only activate camera for attendance and registration
    if 'attendance' in referer or 'register' in referer:
        return StreamingHttpResponse(gen_frames(), content_type='multipart/x-mixed-replace; boundary=frame')
    else:
        # Return a placeholder image when camera is not needed
        placeholder_path = os.path.join(settings.STATIC_ROOT, 'images', 'camera_off.jpg')
        
        # If placeholder doesn't exist, create a simple black image
        if not os.path.exists(placeholder_path):
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(placeholder_path), exist_ok=True)
            
            # Create a black image with text
            img = np.zeros((480, 640, 3), np.uint8)
            cv2.putText(img, "Camera Off", (220, 240), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
            cv2.imwrite(placeholder_path, img)
        
        # Read the placeholder image
        with open(placeholder_path, 'rb') as f:
            placeholder = f.read()
        
        return HttpResponse(placeholder, content_type='image/jpeg')


@csrf_exempt
def mark_attendance(request):
    global recognized_name, webcam_active, face_position

    # Debug information
    print(f"Face detection status: {face_position['detected']}")
    print(f"Recognized name: {recognized_name}")

    # If no face is detected
    if not face_position["detected"]:
        return JsonResponse({"message": "No face detected"})
    
    # Check if the user is logged in
    if not request.user.is_authenticated:
        return JsonResponse({"message": "You must be logged in to mark attendance"})
    
    # Get the logged-in user's name
    logged_in_user_name = request.user.userprofile.name
    
    # If the recognized person is not the logged-in user, treat as unknown
    if recognized_name != logged_in_user_name and recognized_name != "Unknown":
        print(f"Recognized {recognized_name} but logged-in user is {logged_in_user_name}")
        return JsonResponse({"message": "Only the logged-in user can mark their own attendance"})
    
    # If the recognized name is Unknown
    if recognized_name == "Unknown":
        return JsonResponse({"message": "User not recognized"})
    
    try:
        # Use the logged-in user directly
        user = request.user.userprofile
        
        # Check if the user already has an attendance record for today
        today = timezone.now().date()
        existing_attendance = Attendance.objects.filter(
            user=user,
            timestamp__date=today
        ).exists()
        
        if existing_attendance:
            return JsonResponse({"message": f"{user.name} already marked attendance today"})
        
        # Create attendance record
        Attendance.objects.create(user=user)
        
        # STOP THE WEBCAM after successful attendance
        webcam_active = False
        
        # Release the camera
        global cap
        if cap.isOpened():
            cap.release()
        
        return JsonResponse({"message": f"Attendance marked for {recognized_name}"})
    except UserProfile.DoesNotExist:
        return JsonResponse({"message": "User not registered in the system"})
    except Exception as e:
        return JsonResponse({"message": f"Error marking attendance: {str(e)}"})


@require_GET
def get_recognized_name(request):
    global recognized_name, face_position
    # Print debug information
    print(f"Current recognized name: {recognized_name}")
    print(f"Face detection status: {face_position['detected']}")
    
    return JsonResponse({
        'name': recognized_name if recognized_name else "Unknown",
        'face_position': face_position
    })


FACE_DATA_DIR = 'faces'
if not os.path.exists(FACE_DATA_DIR):
    os.makedirs(FACE_DATA_DIR)


def register(request):
    if request.method == 'POST':
        try:
            # Extract form data
            name = request.POST.get('name')
            std_id = request.POST.get('std_id')
            department = request.POST.get('department')
            course = request.POST.get('course')
            year = request.POST.get('year')
            semester = request.POST.get('semester')
            class_division = request.POST.get('class_division')
            roll_no = request.POST.get('roll_no')
            gender = request.POST.get('gender')
            dob = request.POST.get('dob')
            email = request.POST.get('email')
            mobile = request.POST.get('mobile')
            address = request.POST.get('address')
            tutor_name = request.POST.get('tutor_name')
            username = request.POST.get('username')
            password = request.POST.get('password')
            face_image_path = request.POST.get('face_image_path')
            photo_option = request.POST.get('photo_option')
            
            print(f"[INFO] Registering user: {name} (ID: {std_id})")
            
            # Check if user with this std_id already exists
            if UserProfile.objects.filter(std_id=std_id).exists():
                messages.error(request, f"Student ID {std_id} is already registered.")
                return render(request, 'register.html')
            
            # Create Django user
            try:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password
                )
                print(f"[INFO] Created Django user: {username}")
            except Exception as e:
                print(f"[ERROR] Failed to create Django user: {e}")
                messages.error(request, f"Failed to create user account: {str(e)}")
                return render(request, 'register.html')
            
            # Create UserProfile
            try:
                profile = UserProfile(
                    user=user,
                    name=name,
                    std_id=std_id,
                    department=department,
                    course=course,
                    year=year,
                    semester=semester,
                    class_division=class_division,
                    roll_no=roll_no,
                    gender=gender,
                    email=email,
                    mobile=mobile,
                    address=address,
                    tutor_name=tutor_name
                )
                
                # Handle date of birth
                if dob:
                    profile.dob = dob
                
                # Handle face image
                if photo_option == 'take' and face_image_path:
                    profile.face_image = face_image_path
                    profile.has_photo = True
                    print(f"[INFO] Assigned face image: {face_image_path}")
                
                # Save the profile
                profile.save()
                print(f"[INFO] Created user profile for {name}")
                
                messages.success(request, f"Registration successful for {name}!")
                return redirect('home')
            except Exception as e:
                print(f"[ERROR] Failed to create user profile: {e}")
                # Delete the Django user if profile creation fails
                user.delete()
                messages.error(request, f"Failed to create profile: {str(e)}")
        except Exception as e:
            print(f"[ERROR] Registration error: {e}")
            messages.error(request, f"Registration error: {str(e)}")
    
    return render(request, 'register.html')


UPLOAD_PATH = 'faces/'
@csrf_exempt
def capture_face(request):
    if request.method == 'POST':
        try:
            # Get the base64 encoded image
            image_data = request.POST.get('image')
            student_id = request.POST.get('student_id')
            
            print(f"[INFO] Capturing face for student ID: {student_id}")
            
            # Remove the data URL prefix
            if image_data and ',' in image_data:
                image_data = image_data.split(',')[1]
            
            # Decode the base64 image
            image_bytes = base64.b64decode(image_data)
            
            # Create a file name for the image
            file_name = f"{student_id}_{get_random_string(8)}.jpg"
            file_path = os.path.join(UPLOAD_PATH, file_name)
            
            # Make sure the directory exists
            os.makedirs(os.path.dirname(file_path), exist_ok=True)
            
            # Save the image to the file system
            path = default_storage.save(file_path, ContentFile(image_bytes))
            print(f"[INFO] Face image saved to: {path}")
            
            # Verify the image contains a face
            try:
                # Load the saved image and check for faces
                saved_image_path = os.path.join(settings.MEDIA_ROOT, path)
                if os.path.exists(saved_image_path):
                    image = face_recognition.load_image_file(saved_image_path)
                    face_locations = face_recognition.face_locations(image)
                    
                    if face_locations:
                        print(f"[INFO] Face detected in captured image. Locations: {face_locations}")
                        return JsonResponse({'success': True, 'message': 'Face captured successfully', 'path': path})
                    else:
                        print(f"[WARNING] No face detected in captured image")
                        return JsonResponse({'success': False, 'message': 'No face detected in the image. Please try again with a clearer face image.'})
                else:
                    print(f"[ERROR] Saved image not found at: {saved_image_path}")
            except Exception as e:
                print(f"[ERROR] Error verifying face in image: {e}")
                # Continue anyway since we at least saved the image
            
            return JsonResponse({'success': True, 'message': 'Face captured successfully', 'path': path})
        except Exception as e:
            print(f"[ERROR] Error capturing face: {e}")
            return JsonResponse({'success': False, 'message': f'Error: {str(e)}'})
    
    return JsonResponse({'success': False, 'message': 'Invalid request method'})


@require_POST
@csrf_exempt
def restart_camera(request):
    global webcam_active, cap, face_position, recognized_name
    
    # Reset face detection state
    face_position = {
        "top": 0,
        "right": 0,
        "bottom": 0,
        "left": 0,
        "detected": False
    }
    recognized_name = "Unknown"
    
    try:
        # Ensure the camera is properly released
        if cap is not None:
            cap.release()
            print("[INFO] Released existing camera in restart_camera")
            # No delay needed for faster initialization
            cap = None  # Set to None to ensure clean state
        
        # Reinitialize camera with optimized approach
        webcam_active = True
        print("[INFO] Reinitializing camera in restart_camera...")
        
        # Direct initialization with optimized parameters
        cap = cv2.VideoCapture(0)
        
        # Set buffer size to minimum for faster startup
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        # Set lower resolution for faster processing
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        
        # Set FPS to 30 for better performance
        cap.set(cv2.CAP_PROP_FPS, 30)
        
        # Check if camera opened successfully
        if not cap.isOpened():
            print("[ERROR] Camera failed to open with default settings in restart_camera")
            # Try alternative approach
            cap = cv2.VideoCapture(0)
            time.sleep(1)
            
            if not cap.isOpened():
                print("[ERROR] Camera failed to open with all attempts in restart_camera")
                return JsonResponse({"message": "Failed to restart camera. Please check if another application is using the camera."})
        
        print("[SUCCESS] Camera restarted successfully")
        return JsonResponse({"message": "Camera restarted successfully"})
    
    except Exception as e:
        print(f"[ERROR] Exception during camera restart: {e}")
        return JsonResponse({"message": f"Error restarting camera: {str(e)}"})

@csrf_exempt
def stop_camera(request):
    global cap, webcam_active
    
    try:
        if cap is not None:
            if cap.isOpened():
                cap.release()
                print("[INFO] Camera successfully released in stop_camera")
            cap = None  # Set to None to ensure clean state
        
        webcam_active = False
        return JsonResponse({"message": "Camera released successfully"})
    except Exception as e:
        print(f"[ERROR] Exception during camera stop: {e}")
        return JsonResponse({"message": f"Error stopping camera: {str(e)}"})


@csrf_exempt
def page_unload(request):
    """Handle camera cleanup when a page is unloaded"""
    global cap, webcam_active
    
    try:
        # Get the page that was unloaded
        referer = request.META.get('HTTP_REFERER', '')
        print(f"[INFO] Page unloaded: {referer}")
        
        # Only release camera if we're leaving attendance or register pages
        if 'attendance' in referer or 'register' in referer:
            if cap is not None:
                if cap.isOpened():
                    cap.release()
                    print("[INFO] Camera released due to page unload")
                cap = None
            webcam_active = False
            print("[INFO] Camera resources cleaned up")
        
        return JsonResponse({"success": True})
    except Exception as e:
        print(f"[ERROR] Exception during page unload cleanup: {e}")
        return JsonResponse({"success": False, "error": str(e)})


@login_required(login_url='login')
def dashboard(request):
    # Import required modules at the beginning
    from django.utils import timezone
    import json
    from datetime import timedelta
    
    # Check if user is an admin, if not redirect to home page
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access the dashboard.')
        return redirect('home')
    user_count = UserProfile.objects.count()
    # Count users with face_image as registered
    registered_count = UserProfile.objects.exclude(face_image='').count()
    attendance_count = Attendance.objects.count()
    latest_attendance = Attendance.objects.order_by('-timestamp')[:10]
    
    # Get all users for the users table
    all_users = UserProfile.objects.all()
    
    # Get all attendance records for the attendance table
    all_attendance = Attendance.objects.all().order_by('-timestamp')[:50]  # Limit to 50 most recent
    
    # Get attendance statistics by date
    attendance_by_date_raw = Attendance.objects.extra(
        select={'date': "DATE(timestamp)"}
    ).values('date').annotate(count=Count('id')).order_by('-date')[:14]  # Last 14 days
    
    # Convert date objects to formatted strings for template use
    attendance_by_date = []
    for day in attendance_by_date_raw:
        if day['date']:
            date_str = day['date'].strftime('%Y-%m-%d') if hasattr(day['date'], 'strftime') else str(day['date'])
            attendance_by_date.append({
                'date': day['date'],
                'date_str': date_str,
                'count': day['count']
            })
    
    # Bar chart: Attendance count per user
    attendance_per_user = Attendance.objects.values('user__name').annotate(count=Count('id'))
    
    # Get today's attendance count
    today = timezone.now().date()
    today_attendance_count = Attendance.objects.filter(timestamp__date=today).count()
    
    # Get last 7 days attendance for bar chart
    
    # Calculate date range for the last 7 days
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=6)  # 7 days including today
    
    # Initialize data for all 7 days (even days with no attendance)
    last_7_days_data = []
    date_labels = []
    
    for i in range(7):
        current_date = start_date + timedelta(days=i)
        date_labels.append(current_date.strftime('%a, %b %d'))  # Format: Mon, Jan 01
        
        # Count attendance for this day
        day_count = Attendance.objects.filter(timestamp__date=current_date).count()
        last_7_days_data.append(day_count)
    
    # Calculate attendance percentage for pie chart
    total_registered_students = registered_count
    
    # Get unique students who attended today
    today_unique_attendees = Attendance.objects.filter(timestamp__date=today).values('user').distinct().count()
    
    # Calculate percentages for pie chart
    if total_registered_students > 0:
        attendance_percentage = round((today_unique_attendees / total_registered_students) * 100)
        absent_percentage = 100 - attendance_percentage
    else:
        attendance_percentage = 0
        absent_percentage = 0
    
    # Prepare pie chart data
    pie_chart_data = {
        'labels': ['Present', 'Absent'],
        'data': [attendance_percentage, absent_percentage]
    }
    
    return render(request, 'dashboard.html', {
        'user_count': user_count,
        'registered_count': registered_count,
        'attendance_count': attendance_count,
        'today_attendance_count': today_attendance_count,
        'latest_attendance': latest_attendance,
        'all_users': all_users,
        'all_attendance': all_attendance,
        'attendance_by_date': list(attendance_by_date),
        'unregistered_count': user_count - registered_count,
        'attendance_per_user': list(attendance_per_user),
        # New data for charts
        'last_7_days_data': json.dumps(last_7_days_data),
        'date_labels': json.dumps(date_labels),
        'pie_chart_data': json.dumps(pie_chart_data),
        'attendance_percentage': attendance_percentage,
        'absent_percentage': absent_percentage,
    })


@login_required(login_url='login')
def export_attendance_csv(request):
    """
    Export attendance records as CSV file
    """
    # Check if user is admin
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to export data.')
        return redirect('home')
    
    # Create the HttpResponse object with the appropriate CSV header
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="attendance_records.csv"'
    
    # Create the CSV writer
    writer = csv.writer(response)
    
    # Write the header row
    writer.writerow(['Student ID', 'Name', 'Date', 'Time'])
    
    # Get all attendance records
    attendance_records = Attendance.objects.all().order_by('-timestamp')
    
    # Write the data rows
    for record in attendance_records:
        writer.writerow([
            record.user.std_id,
            record.user.name,
            record.timestamp.strftime('%Y-%m-%d'),
            record.timestamp.strftime('%H:%M:%S')
        ])
    
    return response

@login_required(login_url='login')
def export_attendance_excel(request):
    """
    Export attendance records as Excel file
    """
    # Check if user is admin
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to export data.')
        return redirect('home')
    
    # Create a workbook and add a worksheet
    response = HttpResponse(content_type='application/ms-excel')
    response['Content-Disposition'] = 'attachment; filename=attendance_records.xls'
    
    # Create the Excel workbook and add a worksheet
    wb = xlwt.Workbook(encoding='utf-8')
    ws = wb.add_sheet('Attendance Records')
    
    # Add a bold style for headers
    font_style = xlwt.XFStyle()
    font_style.font.bold = True
    
    # Write the header row
    ws.write(0, 0, 'Student ID', font_style)
    ws.write(0, 1, 'Name', font_style)
    ws.write(0, 2, 'Date', font_style)
    ws.write(0, 3, 'Time', font_style)
    
    # Get all attendance records
    attendance_records = Attendance.objects.all().order_by('-timestamp')
    
    # Start from the first cell below the headers
    row_num = 1
    
    # Style for regular cells
    regular_style = xlwt.XFStyle()
    
    # Iterate over the data and write it out row by row
    for record in attendance_records:
        ws.write(row_num, 0, record.user.std_id, regular_style)
        ws.write(row_num, 1, record.user.name, regular_style)
        ws.write(row_num, 2, record.timestamp.strftime('%Y-%m-%d'), regular_style)
        ws.write(row_num, 3, record.timestamp.strftime('%H:%M:%S'), regular_style)
        row_num += 1
    
    # Save the workbook to the response
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    response.write(output.getvalue())
    
    return response


@login_required(login_url='login')
def student_dashboard(request):
    # Get the current user
    user = request.user
    
    try:
        # Get the user profile for the current user
        user_profile = UserProfile.objects.get(user=user)
        
        # Get attendance records for this user
        attendance_records = Attendance.objects.filter(user=user_profile).order_by('-timestamp')
        
        # Get attendance statistics by date for this user
        attendance_by_date_raw = Attendance.objects.filter(user=user_profile).extra(
            select={'date': "DATE(timestamp)"}
        ).values('date').annotate(count=Count('id')).order_by('-date')[:30]  # Last 30 days
        
        # Convert date objects to formatted strings for template use
        attendance_by_date = []
        for day in attendance_by_date_raw:
            if day['date']:
                date_str = day['date'].strftime('%Y-%m-%d') if hasattr(day['date'], 'strftime') else str(day['date'])
                attendance_by_date.append({
                    'date': day['date'],
                    'date_str': date_str,
                    'count': day['count']
                })
        
        # Get total attendance count
        attendance_count = attendance_records.count()
        
        # Get today's attendance
        today = timezone.now().date()
        today_attendance = attendance_records.filter(timestamp__date=today).exists()
        
        # Get the last 7 days of attendance
        last_7_days = []
        for i in range(7):
            day = today - timezone.timedelta(days=i)
            attended = attendance_records.filter(timestamp__date=day).exists()
            last_7_days.append({
                'date': day.strftime('%Y-%m-%d'),
                'day_name': day.strftime('%A'),
                'attended': attended
            })
        
        # Calculate MONTHLY attendance percentage
        current_month = today.month
        current_year = today.year
        
        # Get the first day of the current month
        first_day_of_month = timezone.datetime(current_year, current_month, 1).date()
        
        # Get the number of days in the current month (up to today)
        days_in_month_so_far = (today - first_day_of_month).days + 1
        
        # Count attendance records for the current month (count distinct days)
        monthly_attendance_days = attendance_records.filter(
            timestamp__date__gte=first_day_of_month,
            timestamp__date__lte=today
        ).values('timestamp__date').distinct().count()
        
        # Calculate the monthly attendance percentage
        if days_in_month_so_far > 0:
            attendance_percentage = round(min(100, (monthly_attendance_days / days_in_month_so_far) * 100))
        else:
            attendance_percentage = 0
            
        # Still calculate days since registration for other stats
        earliest_attendance = attendance_records.last()
        if earliest_attendance:
            earliest_date = earliest_attendance.timestamp.date()
            days_since_registration = (today - earliest_date).days + 1  # +1 to include today
        else:
            days_since_registration = 0
            
        # Format attendance percentage
        attendance_percentage = round(attendance_percentage, 2)
        
        # Get today's check-in time if attended
        today_attendance_record = attendance_records.filter(timestamp__date=today).first()
        today_time = today_attendance_record.timestamp.strftime('%I:%M %p') if today_attendance_record else None
        
        # Check if the current user is an admin viewing another user's profile
        is_admin_view = user_id and (request.user.is_staff or request.user.is_superuser)
        
        return render(request, 'student_dashboard.html', {
            'user_profile': user_profile,
            'attendance_records': attendance_records[:10],  # Show only the 10 most recent records
            'attendance_count': attendance_count,
            'today_attendance': today_attendance,
            'today_time': today_time,
            'current_date': today,
            'week_ago_date': week_ago_date,
            'attendance_by_date': list(attendance_by_date),
            'last_7_days': last_7_days,
            'attendance_percentage': attendance_percentage,
            'days_since_registration': days_since_registration,
            'is_admin_view': is_admin_view,  # Pass this flag to the template
        })
    except UserProfile.DoesNotExist:
        messages.error(request, 'User profile not found. Please contact administrator.')
        return redirect('home')


@login_required(login_url='login')
def export_user_attendance_csv(request, user_id):
    user = get_object_or_404(UserProfile, id=user_id)
    
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{user.name}_attendance.csv"'
    
    writer = csv.writer(response)
    writer.writerow(['Name', 'Timestamp'])
    
    attendances = Attendance.objects.filter(user=user).order_by('-timestamp')
    for attendance in attendances:
        writer.writerow([attendance.user.name, attendance.timestamp.strftime('%Y-%m-%d %H:%M:%S')])
    
    return response


@login_required(login_url='login')
def delete_user(request, user_id):
    if request.method == 'POST':
        try:
            user = UserProfile.objects.get(id=user_id)
            user_name = user.name
            
            # Delete the user
            user.delete()
            messages.success(request, f'User {user_name} has been deleted successfully.')
            return JsonResponse({'status': 'success'})
        except UserProfile.DoesNotExist:
            messages.error(request, 'User not found')
            return JsonResponse({'status': 'error', 'message': 'User not found'}, status=404)
        except Exception as e:
            messages.error(request, f'Error deleting user: {str(e)}')
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    
    return redirect('admin_dashboard')


@login_required(login_url='login')
def delete_attendance(request, attendance_id):
    """
    Delete an attendance record
    """
    # Check if user is admin
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to delete attendance records.')
        return redirect('home')
    
    if request.method == 'POST':
        try:
            # Get the attendance record to delete
            attendance = Attendance.objects.get(id=attendance_id)
            
            # Store info for success message
            student_name = attendance.user.name
            attendance_date = attendance.timestamp.strftime('%Y-%m-%d %H:%M')
            
            # Delete the attendance record
            attendance.delete()
            
            messages.success(request, f'Attendance record for {student_name} on {attendance_date} has been deleted successfully.')
        except Attendance.DoesNotExist:
            messages.error(request, 'Attendance record not found.')
        except Exception as e:
            messages.error(request, f'Error deleting attendance record: {str(e)}')
    
    # Redirect back to the page that initiated the delete
    referer = request.META.get('HTTP_REFERER')
    if referer and 'admin-attendance' in referer:
        return redirect(referer)
    else:
        return redirect('admin_attendance')


@login_required(login_url='login')
def export_attendance_by_date(request, date_str):
    try:
        # Parse the date string (format: YYYY-MM-DD)
        date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="attendance_{date_str}.csv"'
        
        writer = csv.writer(response)
        writer.writerow(['User', 'Timestamp'])
        
        # Get all attendance records for the specified date
        attendances = Attendance.objects.filter(timestamp__date=date_obj).order_by('timestamp')
        
        for attendance in attendances:
            writer.writerow([attendance.user.name, attendance.timestamp.strftime('%Y-%m-%d %H:%M:%S')])
        
        return response
    except Exception as e:
        messages.error(request, f'Error exporting attendance: {str(e)}')
        return redirect('dashboard')


@login_required(login_url='login')
def export_all_data_excel(request):
    response = HttpResponse(content_type='application/ms-excel')
    response['Content-Disposition'] = 'attachment; filename="all_attendance_data.xls"'
    
    wb = xlwt.Workbook(encoding='utf-8')
    
    # Users sheet
    ws_users = wb.add_sheet('Users')
    row_num = 0
    font_style = xlwt.XFStyle()
    font_style.font.bold = True
    
    columns = ['ID', 'Name', 'Registered', 'Attendance Count']
    for col_num, column_title in enumerate(columns):
        ws_users.write(row_num, col_num, column_title, font_style)
    
    font_style = xlwt.XFStyle()
    users = UserProfile.objects.all()
    
    for user in users:
        row_num += 1
        attendance_count = Attendance.objects.filter(user=user).count()
        ws_users.write(row_num, 0, user.id, font_style)
        ws_users.write(row_num, 1, user.name, font_style)
        ws_users.write(row_num, 2, 'Yes' if user.face_image else 'No', font_style)
        ws_users.write(row_num, 3, attendance_count, font_style)
    
    # Attendance sheet
    ws_attendance = wb.add_sheet('Attendance Records')
    row_num = 0
    font_style = xlwt.XFStyle()
    font_style.font.bold = True
    
    columns = ['ID', 'User', 'Date', 'Time']
    for col_num, column_title in enumerate(columns):
        ws_attendance.write(row_num, col_num, column_title, font_style)
    
    font_style = xlwt.XFStyle()
    attendances = Attendance.objects.all().order_by('-timestamp')
    
    for attendance in attendances:
        row_num += 1
        ws_attendance.write(row_num, 0, attendance.id, font_style)
        ws_attendance.write(row_num, 1, attendance.user.name, font_style)
        ws_attendance.write(row_num, 2, attendance.timestamp.strftime('%Y-%m-%d'), font_style)
        ws_attendance.write(row_num, 3, attendance.timestamp.strftime('%H:%M:%S'), font_style)
    
    # Daily Summary sheet
    ws_daily = wb.add_sheet('Daily Summary')
    row_num = 0
    font_style = xlwt.XFStyle()
    font_style.font.bold = True
    
    columns = ['Date', 'Attendance Count']
    for col_num, column_title in enumerate(columns):
        ws_daily.write(row_num, col_num, column_title, font_style)
    
    font_style = xlwt.XFStyle()
    daily_summary = Attendance.objects.extra(
        select={'date': "DATE(timestamp)"}
    ).values('date').annotate(count=Count('id')).order_by('-date')
    
    for summary in daily_summary:
        row_num += 1
        ws_daily.write(row_num, 0, summary['date'].strftime('%Y-%m-%d'), font_style)
        ws_daily.write(row_num, 1, summary['count'], font_style)
    
    wb.save(response)
    return response


@login_required(login_url='login')
def student_dashboard(request):
    # Get the current user
    user = request.user
    
    try:
        # Get the user profile for the current user
        user_profile = UserProfile.objects.get(user=user)
        
        # Get attendance records for this user
        attendance_records = Attendance.objects.filter(user=user_profile).order_by('-timestamp')
        
        # Get attendance statistics by date for this user
        attendance_by_date_raw = Attendance.objects.filter(user=user_profile).extra(
            select={'date': "DATE(timestamp)"}
        ).values('date').annotate(count=Count('id')).order_by('-date')[:30]  # Last 30 days
        
        # Convert date objects to formatted strings for template use
        attendance_by_date = []
        for day in attendance_by_date_raw:
            if day['date']:
                date_str = day['date'].strftime('%Y-%m-%d') if hasattr(day['date'], 'strftime') else str(day['date'])
                attendance_by_date.append({
                    'date': day['date'],
                    'date_str': date_str,
                    'count': day['count']
                })
        
        # Get total attendance count
        attendance_count = attendance_records.count()
        
        # Get today's attendance
        today = timezone.now().date()
        today_attendance = attendance_records.filter(timestamp__date=today).exists()
        
        # Get the last 7 days of attendance
        last_7_days = []
        for i in range(7):
            day = today - timezone.timedelta(days=i)
            attended = attendance_records.filter(timestamp__date=day).exists()
            last_7_days.append({
                'date': day.strftime('%Y-%m-%d'),
                'day_name': day.strftime('%A'),
                'attended': attended
            })
        
        # Calculate MONTHLY attendance percentage
        current_month = today.month
        current_year = today.year
        
        # Get the first day of the current month
        first_day_of_month = timezone.datetime(current_year, current_month, 1).date()
        
        # Get the number of days in the current month (up to today)
        days_in_month_so_far = (today - first_day_of_month).days + 1
        
        # Count attendance records for the current month (count distinct days)
        monthly_attendance_days = attendance_records.filter(
            timestamp__date__gte=first_day_of_month,
            timestamp__date__lte=today
        ).values('timestamp__date').distinct().count()
        
        # Calculate the monthly attendance percentage
        if days_in_month_so_far > 0:
            attendance_percentage = round(min(100, (monthly_attendance_days / days_in_month_so_far) * 100))
        else:
            attendance_percentage = 0
            
        # Still calculate days since registration for other stats
        earliest_attendance = attendance_records.last()
        if earliest_attendance:
            earliest_date = earliest_attendance.timestamp.date()
            days_since_registration = (today - earliest_date).days + 1  # +1 to include today
        else:
            days_since_registration = 0
            
        # Format attendance per@csrf_exempt
        def mark_attendance(request):
            global recognized_name, webcam_active, face_position
            
            # Get attendance type from request (default to check_in if not specified)
            attendance_type = request.POST.get('attendance_type', 'check_in')
        
            # Debug information
            print(f"Face detection status: {face_position['detected']}")
            print(f"Recognized name: {recognized_name}")
            print(f"Attendance type: {attendance_type}")
        
            # If no face is detected or the recognized name is Unknown
            if not face_position["detected"]:
                return JsonResponse({"message": "No face detected"})
            
            if recognized_name == "Unknown":
                return JsonResponse({"message": "User not recognized"})
            
            try:
                # Find the user by name
                user = UserProfile.objects.get(name=recognized_name)
                
                # Check if the user already has an attendance record for today with the same type
                today = timezone.now().date()
                existing_attendance = Attendance.objects.filter(
                    user=user,
                    timestamp__date=today,
                    attendance_type=attendance_type
                ).exists()
                
                if existing_attendance:
                    return JsonResponse({"message": f"{recognized_name} already marked {attendance_type.replace('_', ' ')} today"})
                
                # For check_out, verify that there is a check_in record for today
                if attendance_type == 'check_out':
                    check_in_exists = Attendance.objects.filter(
                        user=user,
                        timestamp__date=today,
                        attendance_type='check_in'
                    ).exists()
                    
                    if not check_in_exists:
                        return JsonResponse({"message": f"{recognized_name} needs to check in first before checking out"})
                
                # Create attendance record with the specified type
                attendance = Attendance.objects.create(user=user, attendance_type=attendance_type)
                
                # Format the time for display
                formatted_time = attendance.timestamp.strftime('%I:%M %p')
                
                # STOP THE WEBCAM after successful attendance
                webcam_active = False
                
                # Release the camera
                global cap
                if cap is not None and cap.isOpened():
                    cap.release()
                
                return JsonResponse({
                    "message": f"{attendance_type.replace('_', ' ').title()} marked for {recognized_name} at {formatted_time}",
                    "time": formatted_time
                })
            except UserProfile.DoesNotExist:
                return JsonResponse({"message": "User not registered in the system"})
            except Exception as e:
                return JsonResponse({"message": f"Error marking attendance: {str(e)}"})       
        
        return render(request, 'student_dashboard.html', {
            'user_profile': user_profile,
            'attendance_records': attendance_records[:10],  # Show only the 10 most recent records
            'attendance_count': attendance_count,
            'today_attendance': today_attendance,
            'attendance_by_date': list(attendance_by_date),
            'last_7_days': last_7_days,
            'attendance_percentage': attendance_percentage,
            'days_since_registration': days_since_registration,
        })
    except UserProfile.DoesNotExist:
        messages.error(request, 'User profile not found. Please contact administrator.')
        return redirect('home')

@login_required(login_url='login')
def admin_dashboard(request):
    # Import required modules at the beginning
    from django.utils import timezone
    import json
    from datetime import timedelta
    from django.db.models import Q
    
    # Check if user is an admin, if not redirect to home page
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access the dashboard.')
        return redirect('home')
        
    # Get the active section from the request (for tab navigation)
    active_section = request.GET.get('active_section', 'overview')
    search_query = request.GET.get('search_name', '')
    
    # Print debug information
    print(f"Active section from request: {active_section}")
    
    user_count = UserProfile.objects.count()
    # Count users with face_image as registered
    registered_count = UserProfile.objects.exclude(face_image='').count()
    unregistered_count = user_count - registered_count
    
    # Get today's attendance count
    today = timezone.now().date()
    today_attendance_count = Attendance.objects.filter(timestamp__date=today).count()
    
    # Get all users for the users table - with search filter if provided
    if search_query:
        all_users = UserProfile.objects.filter(
            Q(name__icontains=search_query) | 
            Q(std_id__icontains=search_query) |
            Q(department__icontains=search_query) |
            Q(course__icontains=search_query)
        )
    else:
        all_users = UserProfile.objects.all()
    
    # Get all attendance records for the attendance table - with search filter if provided
    if search_query and active_section == 'attendance':
        all_attendance = Attendance.objects.filter(
            Q(user__name__icontains=search_query) | 
            Q(user__std_id__icontains=search_query)
        ).order_by('-timestamp')[:100]  # Limit to 100 most recent
    else:
        all_attendance = Attendance.objects.all().order_by('-timestamp')[:100]  # Limit to 100 most recent
    
    # Get latest attendance records for dashboard
    latest_attendance = Attendance.objects.order_by('-timestamp')[:10]
    
    # Get attendance statistics by date for the last 7 days
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=6)  # 7 days including today
    
    # Initialize data for all 7 days (even days with no attendance)
    last_7_days_data = []
    date_labels = []
    
    for i in range(7):
        current_date = start_date + timedelta(days=i)
        date_labels.append(current_date.strftime('%a, %b %d'))  # Format: Mon, Jan 01
        
        # Count attendance for this day
        day_count = Attendance.objects.filter(timestamp__date=current_date).count()
        last_7_days_data.append(day_count)
    
    # Calculate attendance percentage for pie chart
    total_registered_students = registered_count
    
    # Get unique students who attended today
    today_unique_attendees = Attendance.objects.filter(timestamp__date=today).values('user').distinct().count()
    
    # Calculate percentages for pie chart
    if total_registered_students > 0:
        attendance_percentage = round((today_unique_attendees / total_registered_students) * 100)
        absent_percentage = 100 - attendance_percentage
    else:
        attendance_percentage = 0
        absent_percentage = 0
    
    # Prepare pie chart data
    pie_chart_data = {
        'labels': ['Present', 'Absent'],
        'data': [attendance_percentage, absent_percentage]
    }
    
    # Get student details if a specific student is selected
    selected_student_id = request.GET.get('student_id')
    selected_student = None
    student_attendance = None
    
    if selected_student_id:
        try:
            selected_student = UserProfile.objects.get(id=selected_student_id)
            student_attendance = Attendance.objects.filter(user=selected_student).order_by('-timestamp')[:10]
        except UserProfile.DoesNotExist:
            messages.error(request, 'Student not found.')
    
    return render(request, 'admin_dashboard.html', {
        'user_count': user_count,
        'registered_count': registered_count,
        'unregistered_count': unregistered_count,
        'today_attendance_count': today_attendance_count,
        'latest_attendance': latest_attendance,
        'all_users': all_users,
        'all_attendance': all_attendance,
        'active_section': active_section,
        'search_query': search_query,
        'last_7_days_data': json.dumps(last_7_days_data),
        'date_labels': json.dumps(date_labels),
        'pie_chart_data': json.dumps(pie_chart_data),
        'attendance_percentage': attendance_percentage,
        'absent_percentage': absent_percentage,
        'selected_student': selected_student,
        'student_attendance': student_attendance,
    })

@login_required(login_url='login')
def student_charts(request):
    # '''Enhanced dashboard for displaying detailed attendance charts and analytics'''
    # Get the current user
    user = request.user
    
    try:
        # Get the user profile for the current user
        # ... (rest of the code remains the same)
        
        # Get attendance records for this user
        attendance_records = Attendance.objects.filter(user=user_profile).order_by('-timestamp')
        
        # Get attendance statistics by date for this user
        attendance_by_date_raw = Attendance.objects.filter(user=user_profile).extra(
            select={'date': "DATE(timestamp)"}
        ).values('date').annotate(count=Count('id')).order_by('-date')[:30]  # Last 30 days
        
        # Convert date objects to formatted strings for template use
        attendance_by_date = []
        for day in attendance_by_date_raw:
            if day['date']:
                date_str = day['date'].strftime('%Y-%m-%d') if hasattr(day['date'], 'strftime') else str(day['date'])
                attendance_by_date.append({
                    'date': day['date'],
                    'date_str': date_str,
                    'count': day['count']
                })
        
        # Get total attendance count
        attendance_count = attendance_records.count()
        
        # Get today's attendance
        today = timezone.now().date()
        today_attendance = attendance_records.filter(timestamp__date=today).exists()
        
        # Get the last 7 days of attendance
        last_7_days = []
        for i in range(7):
            day = today - timezone.timedelta(days=i)
            attended = attendance_records.filter(timestamp__date=day).exists()
            last_7_days.append({
                'date': day.strftime('%Y-%m-%d'),
                'day_name': day.strftime('%A'),
                'attended': attended
            })
        
        # Calculate attendance percentage (assuming one attendance per day)
        # Get the earliest attendance date
        earliest_attendance = attendance_records.last()
        if earliest_attendance:
            earliest_date = earliest_attendance.timestamp.date()
            days_since_registration = (today - earliest_date).days + 1  # +1 to include today
            if days_since_registration > 0:
                attendance_percentage = min(100, (attendance_count / days_since_registration) * 100)
            else:
                attendance_percentage = 0
        else:
            days_since_registration = 0
            attendance_percentage = 0
            
        # Format attendance percentage
        attendance_percentage = round(attendance_percentage, 2)
        
        # Get attendance by day of week (for weekly pattern analysis)
        weekday_counts = [0, 0, 0, 0, 0, 0, 0]  # Monday to Sunday
        weekday_labels = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        for record in attendance_records:
            # Get the weekday (0 = Monday, 6 = Sunday)
            weekday = record.timestamp.weekday()
            weekday_counts[weekday] += 1
        
        # Get attendance by hour (for time pattern analysis)
        hour_counts = [0] * 24  # 24 hours
        hour_labels = [f"{h}:00" for h in range(24)]
        
        for record in attendance_records:
            hour = record.timestamp.hour
            hour_counts[hour] += 1
        
        # Get monthly attendance data for the past 6 months
        monthly_data = []
        for i in range(6):
            month_start = today.replace(day=1) - timezone.timedelta(days=30*i)
            month_end = (month_start.replace(day=28) + timezone.timedelta(days=4)).replace(day=1) - timezone.timedelta(days=1)
            month_count = attendance_records.filter(timestamp__date__gte=month_start, timestamp__date__lte=month_end).count()
            month_name = month_start.strftime('%B')
            monthly_data.append({
                'month': month_name,
                'count': month_count
            })
        
        # Reverse to get chronological order
        monthly_data.reverse()
        
        # Calculate streak information
        current_streak = 0
        longest_streak = 0
        temp_streak = 0
        
        # Check if user attended today
        if today_attendance:
            current_streak = 1
            temp_streak = 1
        
        # Calculate streaks by checking consecutive days
        for i in range(1, min(30, days_since_registration)):  # Check up to 30 days or days since registration
            day = today - timezone.timedelta(days=i)
            prev_day = today - timezone.timedelta(days=i-1)
            
            day_attended = attendance_records.filter(timestamp__date=day).exists()
            prev_day_attended = attendance_records.filter(timestamp__date=prev_day).exists()
            
            if day_attended:
                if prev_day_attended and current_streak > 0:  # Continue current streak
                    current_streak += 1
                temp_streak += 1
            else:
                temp_streak = 0
            
            longest_streak = max(longest_streak, temp_streak)
        
        return render(request, 'student_charts.html', {
            'user_profile': user_profile,
            'attendance_records': attendance_records[:10],  # Show only the 10 most recent records
            'attendance_count': attendance_count,
            'today_attendance': today_attendance,
            'attendance_by_date': attendance_by_date,
            'last_7_days': last_7_days,
            'attendance_percentage': attendance_percentage,
            'days_since_registration': days_since_registration,
            'today': today,  # Pass today's date for formatting
            'weekday_counts': weekday_counts,
            'weekday_labels': weekday_labels,
            'hour_counts': hour_counts,
            'hour_labels': hour_labels,
            'monthly_data': monthly_data,
            'current_streak': current_streak,
            'longest_streak': longest_streak,
        })
    except UserProfile.DoesNotExist:
        messages.error(request, 'User profile not found. Please contact administrator.')
        return redirect('home')

@login_required(login_url='login')
def admin_dashboard(request):
    # Import required modules at the beginning
    from django.utils import timezone
    import json
    from datetime import timedelta
    
    # Check if user is an admin, if not redirect to home page
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access the dashboard.')
        return redirect('home')
        
    # Get the active section from the request (for tab navigation)
    active_section = request.GET.get('active_section', 'overview')
    search_query = request.GET.get('search_name', '')
    
    # Print debug information
    print(f"Active section from request: {active_section}")
    
    user_count = UserProfile.objects.count()
    # Count users with face_image as registered
    registered_count = UserProfile.objects.exclude(face_image='').count()
    unregistered_count = user_count - registered_count
    
    # Get today's attendance count
    today = timezone.now().date()
    today_attendance_count = Attendance.objects.filter(timestamp__date=today).count()
    
    # Get all users for the users table
    all_users = UserProfile.objects.all()
    
    # Get latest attendance records
    latest_attendance = Attendance.objects.order_by('-timestamp')[:10]
    
    # Get attendance statistics by date for the last 7 days
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=6)  # 7 days including today
    
    # Initialize data for all 7 days (even days with no attendance)
    last_7_days_data = []
    date_labels = []
    
    for i in range(7):
        current_date = start_date + timedelta(days=i)
        date_labels.append(current_date.strftime('%a, %b %d'))  # Format: Mon, Jan 01
        
        # Count attendance for this day
        day_count = Attendance.objects.filter(timestamp__date=current_date).count()
        last_7_days_data.append(day_count)
    
    # Calculate attendance percentage for pie chart
    total_registered_students = registered_count
    
    # Get unique students who attended today
    today_unique_attendees = Attendance.objects.filter(timestamp__date=today).values('user').distinct().count()
    
    # Calculate percentages for pie chart
    if total_registered_students > 0:
        attendance_percentage = round((today_unique_attendees / total_registered_students) * 100)
        absent_percentage = 100 - attendance_percentage
    else:
        attendance_percentage = 0
        absent_percentage = 0
    
    # Prepare pie chart data
    pie_chart_data = {
        'labels': ['Present', 'Absent'],
        'data': [attendance_percentage, absent_percentage]
    }
    
    # Get student details if a specific student is selected
    selected_student_id = request.GET.get('student_id')
    selected_student = None
    student_attendance = None
    
    if selected_student_id:
        try:
            selected_student = UserProfile.objects.get(id=selected_student_id)
            student_attendance = Attendance.objects.filter(user=selected_student).order_by('-timestamp')[:10]
        except UserProfile.DoesNotExist:
            messages.error(request, 'Student not found.')
    
    return render(request, 'admin_dashboard.html', {
        'user_count': user_count,
        'registered_count': registered_count,
        'unregistered_count': unregistered_count,
        'today_attendance_count': today_attendance_count,
        'latest_attendance': latest_attendance,
        'all_users': all_users,
        'active_section': active_section,
        'search_query': search_query,
        'last_7_days_data': json.dumps(last_7_days_data),
        'date_labels': json.dumps(date_labels),
        'pie_chart_data': json.dumps(pie_chart_data),
        'attendance_percentage': attendance_percentage,
        'absent_percentage': absent_percentage,
        'selected_student': selected_student,
        'student_attendance': student_attendance,
    })

@login_required(login_url='login')
def admin_students(request):
    """
    View for the admin students management page.
    This is a separate page from the admin dashboard.
    """
    # Check if user is an admin, if not redirect to home page
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('home')
    
    # Get all users for the users table
    all_users = UserProfile.objects.all()
    
    # Get student details if a specific student is selected
    selected_student_id = request.GET.get('student_id')
    selected_student = None
    student_attendance = None
    
    if selected_student_id:
        try:
            selected_student = UserProfile.objects.get(id=selected_student_id)
            student_attendance = Attendance.objects.filter(user=selected_student).order_by('-timestamp')[:10]
        except UserProfile.DoesNotExist:
            messages.error(request, 'Student not found.')
    
    return render(request, 'admin_students.html', {
        'all_users': all_users,
        'selected_student': selected_student,
        'student_attendance': student_attendance,
    })

@login_required(login_url='login')
def admin_attendance(request):
    """
    View for the admin attendance management page.
    This is a separate page from the admin dashboard.
    """
    # Check if user is an admin, if not redirect to home page
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('home')
    
    # Get filter parameters
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    student_id = request.GET.get('student_id')
    
    # Base query
    attendance_records = Attendance.objects.all().order_by('-timestamp')
    
    # Apply filters if provided
    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
            attendance_records = attendance_records.filter(timestamp__date__gte=date_from_obj)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
            attendance_records = attendance_records.filter(timestamp__date__lte=date_to_obj)
        except ValueError:
            pass
    
    if student_id:
        attendance_records = attendance_records.filter(user_id=student_id)
    
    # Limit to latest 100 records for performance
    attendance_records = attendance_records[:100]
    
    # Get all users for the student filter dropdown
    all_users = UserProfile.objects.all()
    
    return render(request, 'admin_attendance.html', {
        'attendance_records': attendance_records,
        'all_users': all_users,
    })

@login_required(login_url='login')
def admin_reports(request):
    """
    View for the admin reports page.
    This is a separate page from the admin dashboard.
    """
    # Check if user is an admin, if not redirect to home page
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('home')
    
    # Get attendance data for charts
    today = datetime.now().date()
    last_7_days = [(today - timedelta(days=i)) for i in range(6, -1, -1)]
    date_labels = [day.strftime('%d %b') for day in last_7_days]
    
    # Count attendance for each of the last 7 days
    last_7_days_data = []
    for day in last_7_days:
        count = Attendance.objects.filter(timestamp__date=day).count()
        last_7_days_data.append(count)
    
    # Calculate attendance percentage for pie chart
    total_students = UserProfile.objects.count()
    today_attendance = Attendance.objects.filter(timestamp__date=today).values('user').distinct().count()
    
    if total_students > 0:
        attendance_percentage = round((today_attendance / total_students) * 100)
        absent_percentage = 100 - attendance_percentage
    else:
        attendance_percentage = 0
        absent_percentage = 0
    
    # Get all users for the student report dropdown
    all_users = UserProfile.objects.all()
    
    return render(request, 'admin_reports.html', {
        'date_labels': json.dumps(date_labels),
        'last_7_days_data': json.dumps(last_7_days_data),
        'attendance_percentage': attendance_percentage,
        'absent_percentage': absent_percentage,
        'all_users': all_users,
    })

@login_required(login_url='login')
def admin_settings(request):
    """
    View for the admin settings page.
    This is a separate page from the admin dashboard.
    """
    # Check if user is an admin, if not redirect to home page
    if not request.user.is_staff and not request.user.is_superuser:
        messages.error(request, 'You do not have permission to access this page.')
        return redirect('home')
    
    # In a real application, we would load settings from the database
    # For now, we'll use dummy settings
    settings = {
        'institution_name': 'Your Institution',
        'academic_year': '2024-2025',
        'system_email': 'admin@example.com',
        'attendance_window': 15,
        'late_threshold': 30,
        'allow_late_attendance': True,
        'require_checkout': False,
        'recognition_threshold': 0.6,
        'enable_liveness_detection': True,
        'save_attendance_images': False,
        'email_notifications': True,
        'absence_alerts': False,
        'daily_reports': True,
    }
    
    return render(request, 'admin_settings.html', {
        'settings': settings,
    })
