from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import (
    UserProfile, Course, Topic, Lesson, Assignment, Submission,
    ChatMessage, Announcement, Notification, ToxicSettings, ToxicMessage,
)


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    fields = ('full_name',)


class UserAdmin(BaseUserAdmin):
    inlines = (UserProfileInline,)
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Access', {'fields': ('is_active', 'is_staff')}),
    )
    list_display = ('username', 'get_full_name', 'is_staff', 'is_active')

    def get_full_name(self, obj):
        return getattr(obj.profile, 'full_name', '—')
    get_full_name.short_description = 'Full Name'


admin.site.unregister(User)
admin.site.register(User, UserAdmin)
admin.site.register(Course)
admin.site.register(Topic)
admin.site.register(Lesson)
admin.site.register(Assignment)
admin.site.register(Submission)
admin.site.register(ChatMessage)
admin.site.register(Announcement)
admin.site.register(Notification)
admin.site.register(ToxicSettings)
admin.site.register(ToxicMessage)
