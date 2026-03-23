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
        
        # Calculate MONTHLY attendance percentage instead of overall
        current_month = today.month
        current_year = today.year
        
        # Get the first day of the current month
        first_day_of_month = timezone.datetime(current_year, current_month, 1).date()
        
        # Get the number of days in the current month (up to today)
        days_in_month_so_far = (today - first_day_of_month).days + 1
        
        # Count attendance records for the current month (count distinct days)
        monthly_attendance_count = attendance_records.filter(
            timestamp__date__gte=first_day_of_month,
            timestamp__date__lte=today
        ).values('timestamp__date').distinct().count()
        
        # Calculate the monthly attendance percentage
        if days_in_month_so_far > 0:
            attendance_percentage = round(min(100, (monthly_attendance_count / days_in_month_so_far) * 100))
        else:
            attendance_percentage = 0
            
        # Still calculate days since registration for other stats
        earliest_attendance = attendance_records.last()
        if earliest_attendance:
            earliest_date = earliest_attendance.timestamp.date()
            days_since_registration = (today - earliest_date).days + 1  # +1 to include today
        else:
            days_since_registration = 0
        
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
