from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from django.contrib.auth.models import User
from .models import (
    UserProfile, Course, Topic, Lesson, Assignment, Submission,
    ChatMessage, SubmissionComment, Announcement, AnnouncementRead,
    Notification, ToxicSettings, ToxicMessage,
)


class AuthTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = {
            'id': self.user.id,
            'username': self.user.username,
            'is_staff': self.user.is_staff,
        }
        return data


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class UserRegisterSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(write_only=True, required=False, default='')

    class Meta:
        model = User
        fields = ('username', 'password', 'full_name')
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        full_name = validated_data.pop('full_name', '')
        user = User.objects.create_user(**validated_data)
        UserProfile.objects.get_or_create(user=user, defaults={'full_name': full_name})
        return user


class UserProfileSerializer(serializers.ModelSerializer):
    username = serializers.CharField(source='user.username', read_only=True)
    is_staff = serializers.BooleanField(source='user.is_staff', read_only=True)

    class Meta:
        model = UserProfile
        fields = ('id', 'username', 'is_staff', 'full_name')


class LessonSerializer(serializers.ModelSerializer):
    assignment_id = serializers.SerializerMethodField()

    class Meta:
        model = Lesson
        fields = ('id', 'title', 'content', 'order', 'assignment_id')

    def get_assignment_id(self, obj):
        try:
            return obj.assignment.id
        except Assignment.DoesNotExist:
            return None


class TopicSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)

    class Meta:
        model = Topic
        fields = ('id', 'title', 'order', 'lessons')


class CourseSerializer(serializers.ModelSerializer):
    topics = TopicSerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = ('id', 'name', 'topics')


class AssignmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Assignment
        fields = ('id', 'lesson', 'title', 'description', 'deadline')


class SubmissionSerializer(serializers.ModelSerializer):
    assignment = AssignmentSerializer(read_only=True)
    assignment_id = serializers.PrimaryKeyRelatedField(
        queryset=Assignment.objects.all(), source='assignment', write_only=True
    )
    student_name = serializers.CharField(source='student.username', read_only=True)

    class Meta:
        model = Submission
        fields = (
            'id', 'assignment', 'assignment_id', 'student_id', 'student_name',
            'text_answer', 'code_answer', 'file_answer',
            'submitted_at', 'is_late', 'status', 'score', 'feedback', 'reviewed_at',
        )
        read_only_fields = ('submitted_at', 'is_late', 'status', 'score', 'feedback', 'reviewed_at', 'student_id')


class ChatMessageSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = ChatMessage
        fields = ('id', 'sender_id', 'sender_name', 'recipient_id', 'text', 'file', 'file_url', 'created_at', 'is_read')
        read_only_fields = ('sender_id', 'created_at', 'is_read')

    def get_file_url(self, obj):
        if obj.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.file.url)
        return None


class SubmissionCommentSerializer(serializers.ModelSerializer):
    sender_name = serializers.CharField(source='sender.username', read_only=True)

    class Meta:
        model = SubmissionComment
        fields = ('id', 'sender_id', 'sender_name', 'text', 'created_at')
        read_only_fields = ('sender_id', 'created_at')


class AnnouncementSerializer(serializers.ModelSerializer):
    photo_url = serializers.SerializerMethodField()
    read_count = serializers.SerializerMethodField()
    total_students = serializers.SerializerMethodField()

    class Meta:
        model = Announcement
        fields = ('id', 'text', 'photo', 'photo_url', 'created_at', 'read_count', 'total_students')

    def get_photo_url(self, obj):
        if obj.photo:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.photo.url)
        return None

    def get_read_count(self, obj):
        return obj.reads.count() if hasattr(obj, 'reads') else AnnouncementRead.objects.filter(announcement=obj).count()

    def get_total_students(self, obj):
        return User.objects.filter(is_staff=False, is_active=True).count()


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ('id', 'type', 'text', 'link', 'is_read', 'created_at')


class ToxicMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ToxicMessage
        fields = ('id', 'trigger', 'text')


class ToxicSettingsSerializer(serializers.ModelSerializer):
    messages = ToxicMessageSerializer(many=True, read_only=True, source='toxicmessage_set')

    class Meta:
        model = ToxicSettings
        fields = ('id', 'enabled', 'trigger_tab_leave', 'trigger_late_submit', 'messages')

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data['messages'] = ToxicMessageSerializer(ToxicMessage.objects.all(), many=True).data
        return data


class StudentStatsSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    username = serializers.CharField()
    full_name = serializers.CharField()
    submitted = serializers.IntegerField()
    total = serializers.IntegerField()
    avg_score = serializers.FloatField(allow_null=True)
    overdue = serializers.IntegerField()
