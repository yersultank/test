import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone
from django.db.models import Avg, Count, Q
from rest_framework import status
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework.permissions import IsAuthenticated, IsAdminUser, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    UserProfile, Course, Topic, Lesson, Assignment, Submission,
    ChatMessage, SubmissionComment, Announcement, AnnouncementRead,
    Notification, ToxicSettings, ToxicMessage,
)
from .serializers import (
    AuthTokenObtainPairSerializer, LogoutSerializer, UserRegisterSerializer,
    CourseSerializer, TopicSerializer, LessonSerializer,
    AssignmentSerializer, SubmissionSerializer, ChatMessageSerializer,
    SubmissionCommentSerializer, AnnouncementSerializer, NotificationSerializer,
    ToxicSettingsSerializer, ToxicMessageSerializer,
)


# ─── Auth ────────────────────────────────────────────────────────────────────

class LoginView(TokenObtainPairView):
    serializer_class = AuthTokenObtainPairSerializer
    permission_classes = [AllowAny]


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            token = RefreshToken(serializer.validated_data['refresh'])
            token.blacklist()
        except Exception:
            pass
        return Response(status=status.HTTP_205_RESET_CONTENT)


class RegisterView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({'id': user.id, 'username': user.username}, status=status.HTTP_201_CREATED)


# ─── Profile ─────────────────────────────────────────────────────────────────

class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        total = Assignment.objects.count()
        submitted = Submission.objects.filter(student=request.user).count()
        avg = Submission.objects.filter(student=request.user, score__isnull=False).aggregate(a=Avg('score'))['a']
        overdue = Submission.objects.filter(student=request.user, is_late=True).count()
        return Response({
            'id': request.user.id,
            'username': request.user.username,
            'is_staff': request.user.is_staff,
            'full_name': profile.full_name,
            'submitted': submitted,
            'total': total,
            'avg_score': round(avg, 1) if avg else None,
            'overdue': overdue,
        })

    def patch(self, request):
        profile, _ = UserProfile.objects.get_or_create(user=request.user)
        if 'full_name' in request.data:
            profile.full_name = request.data['full_name']
            profile.save()
        if 'new_password' in request.data:
            current = request.data.get('current_password', '')
            if not request.user.check_password(current):
                return Response({'error': 'Wrong current password'}, status=400)
            request.user.set_password(request.data['new_password'])
            request.user.save()
        return Response({'ok': True})


# ─── Course ───────────────────────────────────────────────────────────────────

class CourseView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        course, _ = Course.objects.prefetch_related(
            'topics__lessons__assignment'
        ).get_or_create(pk=1, defaults={'name': 'JavaScript Course'})
        return Response(CourseSerializer(course).data)


class TopicListView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        if not request.user.is_staff:
            return Response(status=403)
        course, _ = Course.objects.get_or_create(pk=1, defaults={'name': 'JavaScript Course'})
        topic = Topic.objects.create(
            course=course,
            title=request.data.get('title', 'New Topic'),
            order=request.data.get('order', 0),
        )
        return Response(TopicSerializer(topic).data, status=201)


class TopicDetailView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        try:
            topic = Topic.objects.get(pk=pk)
        except Topic.DoesNotExist:
            return Response(status=404)
        for field in ('title', 'order'):
            if field in request.data:
                setattr(topic, field, request.data[field])
        topic.save()
        return Response(TopicSerializer(topic).data)

    def delete(self, request, pk):
        try:
            topic = Topic.objects.get(pk=pk)
        except Topic.DoesNotExist:
            return Response(status=404)
        lesson_count = topic.lessons.count()
        if lesson_count and not request.query_params.get('confirm'):
            return Response({'warning': f'Topic has {lesson_count} lessons. Add ?confirm=true to delete.'}, status=400)
        topic.delete()
        return Response(status=204)


class LessonListView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        try:
            topic = Topic.objects.get(pk=request.data.get('topic'))
        except Topic.DoesNotExist:
            return Response({'error': 'Topic not found'}, status=404)
        lesson = Lesson.objects.create(
            topic=topic,
            title=request.data.get('title', 'New Lesson'),
            content=request.data.get('content', ''),
            order=request.data.get('order', 0),
        )
        return Response(LessonSerializer(lesson).data, status=201)


class LessonDetailView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        try:
            lesson = Lesson.objects.get(pk=pk)
        except Lesson.DoesNotExist:
            return Response(status=404)
        for field in ('title', 'content', 'order'):
            if field in request.data:
                setattr(lesson, field, request.data[field])
        lesson.save()
        return Response(LessonSerializer(lesson).data)

    def delete(self, request, pk):
        try:
            lesson = Lesson.objects.get(pk=pk)
        except Lesson.DoesNotExist:
            return Response(status=404)
        sub_count = Submission.objects.filter(assignment__lesson=lesson).count()
        if sub_count and not request.query_params.get('confirm'):
            return Response({'warning': f'Lesson has {sub_count} submissions. Add ?confirm=true to delete.'}, status=400)
        lesson.delete()
        return Response(status=204)


# ─── Assignments ──────────────────────────────────────────────────────────────

class AssignmentListView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = AssignmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assignment = serializer.save()
        return Response(AssignmentSerializer(assignment).data, status=201)


class AssignmentDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            assignment = Assignment.objects.select_related('lesson').get(pk=pk)
        except Assignment.DoesNotExist:
            return Response(status=404)
        return Response(AssignmentSerializer(assignment).data)

    def patch(self, request, pk):
        if not request.user.is_staff:
            return Response(status=403)
        try:
            assignment = Assignment.objects.get(pk=pk)
        except Assignment.DoesNotExist:
            return Response(status=404)
        serializer = AssignmentSerializer(assignment, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)


class MyAssignmentsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        assignments = Assignment.objects.select_related('lesson__topic').all()
        now = timezone.now()
        result = []
        for a in assignments:
            sub = Submission.objects.filter(assignment=a, student=request.user).first()
            result.append({
                'id': a.id,
                'title': a.title,
                'description': a.description,
                'deadline': a.deadline,
                'lesson_id': a.lesson_id,
                'status': sub.status if sub else ('overdue' if now > a.deadline else 'pending'),
                'submission_id': sub.id if sub else None,
                'score': sub.score if sub else None,
                'is_late': sub.is_late if sub else False,
            })
        return Response(result)


# ─── Submissions ─────────────────────────────────────────────────────────────

class SubmissionListView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def post(self, request):
        if request.user.is_staff:
            return Response({'error': 'Admins cannot submit'}, status=403)
        serializer = SubmissionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        assignment = serializer.validated_data['assignment']
        existing = Submission.objects.filter(assignment=assignment, student=request.user).first()
        if existing:
            return Response({'error': 'Already submitted'}, status=400)
        is_late = timezone.now() > assignment.deadline
        submission = serializer.save(student=request.user, is_late=is_late)
        if is_late:
            _maybe_toxic(request.user, 'late_submit')
        return Response(SubmissionSerializer(submission).data, status=201)


class SubmissionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        try:
            submission = Submission.objects.select_related('assignment', 'student').get(pk=pk)
        except Submission.DoesNotExist:
            return Response(status=404)
        if not request.user.is_staff and submission.student != request.user:
            return Response(status=403)
        data = SubmissionSerializer(submission).data
        data['comments'] = SubmissionCommentSerializer(
            submission.comments.all(), many=True
        ).data
        return Response(data)


class SubmissionReviewView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request, pk):
        try:
            submission = Submission.objects.get(pk=pk)
        except Submission.DoesNotExist:
            return Response(status=404)
        submission.score = request.data.get('score')
        submission.feedback = request.data.get('feedback', '')
        submission.status = 'reviewed'
        submission.reviewed_at = timezone.now()
        submission.save()
        Notification.objects.create(
            user=submission.student,
            type='assignment',
            text=f'Your submission for "{submission.assignment.title}" was reviewed. Score: {submission.score}/100',
            link=f'/student/assignments/{submission.assignment_id}',
        )
        return Response(SubmissionSerializer(submission).data)


class AdminSubmissionsView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        qs = Submission.objects.select_related('assignment', 'student').order_by('submitted_at')
        status_filter = request.query_params.get('status')
        if status_filter:
            qs = qs.filter(status=status_filter)
        return Response(SubmissionSerializer(qs, many=True).data)


# ─── Students ────────────────────────────────────────────────────────────────

class StudentListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        students = User.objects.filter(is_staff=False, is_active=True).select_related('profile')
        total_assignments = Assignment.objects.count()
        result = []
        for s in students:
            profile = getattr(s, 'profile', None)
            subs = Submission.objects.filter(student=s)
            avg = subs.filter(score__isnull=False).aggregate(a=Avg('score'))['a']
            result.append({
                'id': s.id,
                'username': s.username,
                'full_name': profile.full_name if profile else '',
                'submitted': subs.count(),
                'total': total_assignments,
                'avg_score': round(avg, 1) if avg else None,
                'overdue': subs.filter(is_late=True).count(),
            })
        return Response(result)

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response({'id': user.id, 'username': user.username}, status=201)


class StudentDetailView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request, pk):
        try:
            student = User.objects.get(pk=pk, is_staff=False)
        except User.DoesNotExist:
            return Response(status=404)
        profile = getattr(student, 'profile', None)
        total = Assignment.objects.count()
        subs = Submission.objects.filter(student=student).select_related('assignment')
        avg = subs.filter(score__isnull=False).aggregate(a=Avg('score'))['a']
        return Response({
            'id': student.id,
            'username': student.username,
            'full_name': profile.full_name if profile else '',
            'submitted': subs.count(),
            'total': total,
            'avg_score': round(avg, 1) if avg else None,
            'overdue': subs.filter(is_late=True).count(),
            'submissions': SubmissionSerializer(subs, many=True).data,
        })

    def delete(self, request, pk):
        if not request.query_params.get('confirm'):
            return Response({'warning': 'Add ?confirm=true to delete student'}, status=400)
        try:
            student = User.objects.get(pk=pk, is_staff=False)
        except User.DoesNotExist:
            return Response(status=404)
        student.delete()
        return Response(status=204)


# ─── Chat ─────────────────────────────────────────────────────────────────────

class ChatView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, user_id=None):
        me = request.user
        if me.is_staff:
            if user_id:
                try:
                    other = User.objects.get(pk=user_id)
                except User.DoesNotExist:
                    return Response(status=404)
                msgs = ChatMessage.objects.filter(
                    Q(sender=me, recipient=other) | Q(sender=other, recipient=me)
                ).order_by('created_at')
                return Response(ChatMessageSerializer(msgs, many=True, context={'request': request}).data)
            else:
                students = User.objects.filter(is_staff=False)
                result = []
                for s in students:
                    last = ChatMessage.objects.filter(
                        Q(sender=me, recipient=s) | Q(sender=s, recipient=me)
                    ).order_by('-created_at').first()
                    result.append({
                        'student_id': s.id,
                        'student_username': s.username,
                        'last_message': ChatMessageSerializer(last, context={'request': request}).data if last else None,
                        'unread_count': ChatMessage.objects.filter(sender=s, recipient=me, is_read=False).count(),
                    })
                return Response(result)
        else:
            admin = User.objects.filter(is_staff=True).first()
            if not admin:
                return Response([])
            msgs = ChatMessage.objects.filter(
                Q(sender=me, recipient=admin) | Q(sender=admin, recipient=me)
            ).order_by('created_at')
            ChatMessage.objects.filter(sender=admin, recipient=me, is_read=False).update(is_read=True)
            return Response(ChatMessageSerializer(msgs, many=True, context={'request': request}).data)

    def post(self, request, user_id=None):
        if user_id is None:
            return Response({'error': 'user_id required'}, status=400)
        try:
            recipient = User.objects.get(pk=user_id)
        except User.DoesNotExist:
            return Response(status=404)
        msg = ChatMessage.objects.create(
            sender=request.user,
            recipient=recipient,
            text=request.data.get('text', ''),
        )
        if not recipient.is_staff:
            Notification.objects.create(
                user=recipient,
                type='chat',
                text=f'New message from {request.user.username}',
                link='/student/chat',
            )
        return Response(ChatMessageSerializer(msg, context={'request': request}).data, status=201)


# ─── Announcements ────────────────────────────────────────────────────────────

class AnnouncementListView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get(self, request):
        announcements = Announcement.objects.all()
        AnnouncementRead.objects.bulk_create(
            [AnnouncementRead(announcement=a, user=request.user) for a in announcements
             if not AnnouncementRead.objects.filter(announcement=a, user=request.user).exists()],
            ignore_conflicts=True,
        )
        return Response(AnnouncementSerializer(announcements, many=True, context={'request': request}).data)

    def post(self, request):
        if not request.user.is_staff:
            return Response(status=403)
        ann = Announcement.objects.create(
            text=request.data.get('text', ''),
            photo=request.FILES.get('photo'),
        )
        students = User.objects.filter(is_staff=False, is_active=True)
        Notification.objects.bulk_create([
            Notification(user=s, type='announcement', text=ann.text[:100], link='/student/news')
            for s in students
        ])
        return Response(AnnouncementSerializer(ann, context={'request': request}).data, status=201)


class AnnouncementDetailView(APIView):
    permission_classes = [IsAdminUser]

    def delete(self, request, pk):
        if not request.query_params.get('confirm'):
            return Response({'warning': 'Add ?confirm=true to delete'}, status=400)
        try:
            Announcement.objects.get(pk=pk).delete()
        except Announcement.DoesNotExist:
            return Response(status=404)
        return Response(status=204)


class AnnouncementUnreadCountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        total = Announcement.objects.count()
        read = AnnouncementRead.objects.filter(user=request.user).count()
        return Response({'count': max(0, total - read)})


# ─── Notifications ────────────────────────────────────────────────────────────

class NotificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        notifs = Notification.objects.filter(user=request.user)
        return Response(NotificationSerializer(notifs, many=True).data)

    def post(self, request):
        trigger = request.data.get('trigger')
        if not trigger:
            return Response({'error': 'trigger required'}, status=400)
        notif = _maybe_toxic(request.user, trigger)
        if notif:
            return Response(NotificationSerializer(notif).data, status=201)
        return Response({'ok': True, 'disabled': True})


class NotificationReadAllView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({'ok': True})


class NotificationUnreadCountView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return Response({'count': count})


# ─── Toxic Settings ───────────────────────────────────────────────────────────

class ToxicSettingsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        settings_obj, _ = ToxicSettings.objects.get_or_create(pk=1)
        return Response(ToxicSettingsSerializer(settings_obj).data)

    def patch(self, request):
        if not request.user.is_staff:
            return Response(status=403)
        settings_obj, _ = ToxicSettings.objects.get_or_create(pk=1)
        for field in ('enabled', 'trigger_tab_leave', 'trigger_late_submit'):
            if field in request.data:
                setattr(settings_obj, field, request.data[field])
        settings_obj.save()
        return Response(ToxicSettingsSerializer(settings_obj).data)


class ToxicMessageListView(APIView):
    permission_classes = [IsAdminUser]

    def post(self, request):
        serializer = ToxicMessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        msg = serializer.save()
        return Response(ToxicMessageSerializer(msg).data, status=201)


class ToxicMessageDetailView(APIView):
    permission_classes = [IsAdminUser]

    def patch(self, request, pk):
        try:
            msg = ToxicMessage.objects.get(pk=pk)
        except ToxicMessage.DoesNotExist:
            return Response(status=404)
        serializer = ToxicMessageSerializer(msg, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    def delete(self, request, pk):
        try:
            ToxicMessage.objects.get(pk=pk).delete()
        except ToxicMessage.DoesNotExist:
            return Response(status=404)
        return Response(status=204)


# ─── Dashboard ───────────────────────────────────────────────────────────────

class DashboardView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        now = timezone.now()
        seven_days_ago = now - timedelta(days=7)
        recent = Submission.objects.filter(
            submitted_at__gte=seven_days_ago
        ).select_related('student', 'assignment').order_by('-submitted_at')[:10]

        chart = []
        for i in range(7):
            day = (now - timedelta(days=6 - i)).date()
            count = Submission.objects.filter(submitted_at__date=day).count()
            chart.append({'date': str(day), 'count': count})

        overdue_students = (
            Submission.objects.filter(is_late=True)
            .values('student__id', 'student__username')
            .annotate(count=Count('id'))
            .order_by('-count')[:5]
        )

        return Response({
            'student_count': User.objects.filter(is_staff=False, is_active=True).count(),
            'submitted_count': Submission.objects.count(),
            'pending_count': Submission.objects.filter(status='pending').count(),
            'recent_submissions': [
                {
                    'id': s.id,
                    'student_name': s.student.username,
                    'assignment_title': s.assignment.title,
                    'submitted_at': s.submitted_at,
                    'is_late': s.is_late,
                }
                for s in recent
            ],
            'overdue_students': [
                {'id': r['student__id'], 'name': r['student__username'], 'count': r['count']}
                for r in overdue_students
            ],
            'chart_data': chart,
        })


# ─── Helper ───────────────────────────────────────────────────────────────────

def _maybe_toxic(user, trigger):
    settings_obj, _ = ToxicSettings.objects.get_or_create(pk=1)
    if not settings_obj.enabled:
        return None
    if trigger == 'tab_leave' and not settings_obj.trigger_tab_leave:
        return None
    if trigger == 'late_submit' and not settings_obj.trigger_late_submit:
        return None
    messages = list(ToxicMessage.objects.filter(trigger=trigger))
    if not messages:
        return None
    chosen = random.choice(messages)
    return Notification.objects.create(
        user=user,
        type='toxic',
        text=chosen.text,
        link='/student/notifications',
    )
