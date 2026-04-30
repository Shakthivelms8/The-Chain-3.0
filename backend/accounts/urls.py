from django.urls import path
from . import views
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    # Pages
    path('', views.home_view, name='home'),
    path('register/', views.register_view, name='register'),
    path('signin/', views.signin_view, name='signin'),
    path('community/', views.community_view, name='community'),
    path('goalsheet/', views.goalsheet_view, name='goalsheet'),
    path('library/', views.library_view, name='library'),
    path('download/', views.download_view, name='download'),


    path('fgp/', views.fgp_view, name='fgp'),
    path('reports/', views.reports_view, name='reports'),


    # Test
    path('test/', views.test_api, name='test'),

    # API routes (prefix with /api/ to match your JS)
    path('api/check-email/', views.check_email, name='check_email'),
    path('api/check-username/', views.check_username, name='check_username'),
    path('api/register/', views.register_user, name='register_user'),
    path('api/google-signin/', views.google_signin, name='google_signin'),
    path('api/verify-password/', views.verify_password, name='verify_password'),
    path('api/user/<str:email>/', views.get_user_profile, name='get_user_profile'),
    path('api/user-info/', views.user_info, name='user_info'),
    path("api/check-user/", views.check_user_for_reset, name="check_user_for_reset"),  # note trailing slash
    path("api/reset-password/", views.reset_password, name="reset_password"),  # also trailing slash
    path('dashboard/', views.dashboard, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('signin/', views.signin_view, name='signin'),
    path('settings/', views.settings_view, name='settings'),
    path('api/upload-profile-picture/', views.upload_profile_picture, name='upload_profile_picture'),
    path('api/user-profile/', views.fetch_logged_in_user_profile, name='fetch_logged_in_user_profile'),  # GET
    path('api/user-profile/update/', views.update_profile, name='update_profile'),  # PUT
    path('api/update_password/', views.update_logged_in_password, name='update_logged_in_password'),
    path("api/save-journal/", views.save_journal, name="save_journal"),
    path("api/get-today-journal/", views.get_today_journal, name="get_today_journal"),
    path("api/delete-journal-image/", views.delete_journal_image, name="delete_journal_image"),
    path('blogs/', views.blogs, name='blogs'),  # 👈 new route
    path("api/get-blogs/", views.get_blogs, name="get_blogs"),
    path("api/rephrase/", views.rephrase_text, name="rephrase_text"),
    path("api/rephrase-status/", views.rephrase_status),
    path('api/save-goalsheet/', views.save_goalsheet, name='save_goalsheet'),
    path("api/goalsheet-status/", views.goalsheet_status),
    path('api/get-goalsheet/', views.get_goalsheet, name='get_goalsheet'),
    path("api/generate-library/", views.generate_library, name="generate_library"),
    path("api/refresh-library/", views.refresh_library, name="refresh_library"),
    path("api/book-takeaways/", views.get_book_takeaways, name="book_takeaways"),
    path("api/reports/daily/", views.get_daily_reports),
    path("api/reports/monthly/", views.get_monthly_reports, name="monthly_reports"),
    path("api/reports/generate/", views.generate_report_now, name="generate_report_now"),
    path("api/save-journal-for-date/", views.save_journal_for_date),
    path("api/get-journal-by-date/", views.get_journal_by_date),
    path("api/missed-days/", views.get_missed_days),
    path("api/personal-info/", views.personal_info_view),
    path("api/delete-account/", views.delete_account_view),
    path('api/download-blog/<int:blog_id>/', views.download_blog_pdf, name='download_blog_pdf'),
    path('api/download-blogs/', views.download_bulk_blogs_pdf),
    path("api/send-otp/", views.send_otp),
    path("api/verify-otp/", views.verify_otp),
    path("api/profile-completion/", views.profile_completion_status),
    path("api/community-poll/", views.community_poll),
    path("api/community-poll-stats/", views.community_poll_stats),
    path("api/community-poll-status/", views.community_poll_status),
    
] 
