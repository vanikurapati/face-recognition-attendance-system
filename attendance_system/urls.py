from django.contrib import admin
from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from face_detect import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('attendance/', views.attendance, name='attendance'),
    path('reports/', views.reports, name='reports'),
    path('video_feed/', views.video_feed, name='video_feed'),  
    path('register/', views.register, name='register'),
    path('capture_face/', views.capture_face, name='capture_face'),
 
    path('mark_attendance/', views.mark_attendance, name='mark_attendance'),
    path('get_recognized_name/', views.get_recognized_name, name='get_recognized_name'),
    path('video_feed/', views.video_feed, name='video_feed'),
    path('restart_camera/', views.restart_camera, name='restart_camera'),
    path('stop_camera/', views.stop_camera, name='stop_camera'),
    path('page_unload/', views.page_unload, name='page_unload'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('admin-dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-students/', views.admin_students, name='admin_students'),
    path('admin-attendance/', views.admin_attendance, name='admin_attendance'),
    path('admin-reports/', views.admin_reports, name='admin_reports'),
    path('admin-settings/', views.admin_settings, name='admin_settings'),
    path('student-dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student-charts/', views.student_charts, name='student_charts'),
    
    # Export routes
    path('export/csv/', views.export_attendance_csv, name='export_csv'),
    path('export/excel/', views.export_attendance_excel, name='export_excel'),
    path('export/user/<int:user_id>/csv/', views.export_user_attendance_csv, name='export_user_csv'),
    path('export/date/<str:date_str>/csv/', views.export_attendance_by_date, name='export_date_csv'),
    path('export/all-data/excel/', views.export_all_data_excel, name='export_all_data'),
    
    # User management
    path('delete-user/<int:user_id>/', views.delete_user, name='delete_user'),
    path('delete-attendance/<int:attendance_id>/', views.delete_attendance, name='delete_attendance'),

]+ static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
