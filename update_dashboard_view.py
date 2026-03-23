import os
import re

def update_student_dashboard_function():
    # Path to the views.py file
    views_path = os.path.join('face_detect', 'views.py')
    
    # Read the current content of the file
    with open(views_path, 'r') as file:
        content = file.read()
    
    # Find the student_dashboard function
    student_dashboard_pattern = r'@login_required\(login_url=\'login\'\)\s*def student_dashboard\(request\):(.*?)def '
    match = re.search(student_dashboard_pattern, content, re.DOTALL)
    
    if not match:
        print("Could not find the student_dashboard function in views.py")
        return
    
    # Extract the function body
    function_body = match.group(1)
    
    # Update the last 7 days attendance code
    old_last_7_days_code = """        # Get the last 7 days of attendance
        last_7_days = []
        for i in range(7):
            day = today - timezone.timedelta(days=i)
            attended = attendance_records.filter(timestamp__date=day).exists()
            last_7_days.append({
                'date': day.strftime('%Y-%m-%d'),
                'day_name': day.strftime('%A'),
                'attended': attended
            })"""
    
    new_last_7_days_code = """        # Get the last 7 days of attendance with detailed information
        last_7_days = []
        week_ago_date = today - timezone.timedelta(days=6)
        
        for i in range(7):
            day = today - timezone.timedelta(days=i)
            day_attendance = attendance_records.filter(timestamp__date=day).first()
            attended = day_attendance is not None
            
            # Get check-in time if attended
            check_in_time = day_attendance.timestamp.strftime('%I:%M %p') if day_attendance else None
            
            last_7_days.append({
                'date': day,  # Pass the actual date object
                'day_name': day.strftime('%A'),
                'status': attended,  # Changed from 'attended' to match template
                'time': check_in_time
            })"""
    
    updated_function_body = function_body.replace(old_last_7_days_code, new_last_7_days_code)
    
    # Update the render function call
    old_render_code = """        return render(request, 'student_dashboard.html', {
            'user_profile': user_profile,
            'attendance_records': attendance_records[:10],  # Show only the 10 most recent records
            'attendance_count': attendance_count,
            'today_attendance': today_attendance,
            'attendance_by_date': list(attendance_by_date),
            'last_7_days': last_7_days,
            'attendance_percentage': attendance_percentage,
            'days_since_registration': days_since_registration,
        })"""
    
    new_render_code = """        # Get today's check-in time if attended
        today_attendance_record = attendance_records.filter(timestamp__date=today).first()
        today_time = today_attendance_record.timestamp.strftime('%I:%M %p') if today_attendance_record else None
        
        return render(request, 'student_dashboard.html', {
            'user_profile': user_profile,
            'attendance_records': attendance_records[:10],  # Show only the 10 most recent records
            'attendance_count': attendance_count,
            'today_attended': today_attendance,  # Changed to match template
            'today_time': today_time,
            'current_date': today,
            'week_ago_date': week_ago_date,
            'attendance_by_date': list(attendance_by_date),
            'last_7_days': last_7_days,
            'attendance_percentage': attendance_percentage,
            'days_since_registration': days_since_registration,
        })"""
    
    updated_function_body = updated_function_body.replace(old_render_code, new_render_code)
    
    # Replace the old function body with the updated one
    updated_content = content.replace(function_body, updated_function_body)
    
    # Write the updated content back to the file
    with open(views_path, 'w') as file:
        file.write(updated_content)
    
    print("Successfully updated the student_dashboard function in views.py")

if __name__ == "__main__":
    update_student_dashboard_function()
