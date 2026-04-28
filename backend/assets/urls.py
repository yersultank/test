from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from assets.views import (
    LoginView, LogoutView, RegisterView,
    ProfileView,
    CourseView, TopicListView, TopicDetailView,
    LessonListView, LessonDetailView,
    AssignmentListView, AssignmentDetailView, MyAssignmentsView,
    SubmissionListView, SubmissionDetailView, SubmissionReviewView, AdminSubmissionsView,
    StudentListView, StudentDetailView,
    ChatView,
    AnnouncementListView, AnnouncementDetailView, AnnouncementUnreadCountView,
    NotificationListView, NotificationReadAllView, NotificationUnreadCountView,
    ToxicSettingsView, ToxicMessageListView, ToxicMessageDetailView,
    DashboardView,
)

urlpatterns = [
    # Auth
    path('token/', LoginView.as_view(), name='token-obtain'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token-refresh'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('register/', RegisterView.as_view(), name='register'),

    # Profile
    path('profile/', ProfileView.as_view(), name='profile'),

    # Course
    path('course/', CourseView.as_view(), name='course'),
    path('topics/', TopicListView.as_view(), name='topic-list'),
    path('topics/<int:pk>/', TopicDetailView.as_view(), name='topic-detail'),
    path('lessons/', LessonListView.as_view(), name='lesson-list'),
    path('lessons/<int:pk>/', LessonDetailView.as_view(), name='lesson-detail'),

    # Assignments
    path('assignments/', AssignmentListView.as_view(), name='assignment-list'),
    path('assignments/<int:pk>/', AssignmentDetailView.as_view(), name='assignment-detail'),
    path('my-assignments/', MyAssignmentsView.as_view(), name='my-assignments'),

    # Submissions
    path('submissions/', SubmissionListView.as_view(), name='submission-list'),
    path('submissions/<int:pk>/', SubmissionDetailView.as_view(), name='submission-detail'),
    path('submissions/<int:pk>/review/', SubmissionReviewView.as_view(), name='submission-review'),
    path('admin/submissions/', AdminSubmissionsView.as_view(), name='admin-submissions'),

    # Students
    path('students/', StudentListView.as_view(), name='student-list'),
    path('students/<int:pk>/', StudentDetailView.as_view(), name='student-detail'),

    # Chat
    path('chat/', ChatView.as_view(), name='chat'),
    path('chat/<int:user_id>/', ChatView.as_view(), name='chat-detail'),

    # Announcements
    path('announcements/', AnnouncementListView.as_view(), name='announcement-list'),
    path('announcements/<int:pk>/', AnnouncementDetailView.as_view(), name='announcement-detail'),
    path('announcements/unread-count/', AnnouncementUnreadCountView.as_view(), name='announcement-unread'),

    # Notifications
    path('notifications/', NotificationListView.as_view(), name='notification-list'),
    path('notifications/read-all/', NotificationReadAllView.as_view(), name='notification-read-all'),
    path('notifications/unread-count/', NotificationUnreadCountView.as_view(), name='notification-unread'),

    # Toxic Settings
    path('settings/toxic/', ToxicSettingsView.as_view(), name='toxic-settings'),
    path('settings/toxic/messages/', ToxicMessageListView.as_view(), name='toxic-message-list'),
    path('settings/toxic/messages/<int:pk>/', ToxicMessageDetailView.as_view(), name='toxic-message-detail'),

    # Dashboard
    path('dashboard/', DashboardView.as_view(), name='dashboard'),
]
