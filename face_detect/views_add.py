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
