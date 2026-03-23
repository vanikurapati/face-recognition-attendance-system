# Script to add student_charts function to views.py
with open('face_detect/views.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Remove any corrupted content at the end
if '@ l o g i n _ r e q u i r e d' in content:
    content = content.split('@ l o g i n _ r e q u i r e d')[0]

# Add the student_charts function
student_charts_function = """

@login_required(login_url='login')
def student_charts(request):
    '''View for displaying detailed attendance charts and analytics'''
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
        today = datetime.now().date()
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
                attendance_percentage = (attendance_count / days_since_registration) * 100
            else:
                attendance_percentage = 0
        else:
            days_since_registration = 0
            attendance_percentage = 0
            
        # Format attendance percentage
        attendance_percentage = round(attendance_percentage, 2)
        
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
        })
    except UserProfile.DoesNotExist:
        messages.error(request, 'User profile not found. Please contact administrator.')
        return redirect('home')
"""

content += student_charts_function

with open('face_detect/views.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Successfully added student_charts function to views.py")
