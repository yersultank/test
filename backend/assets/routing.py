from django.urls import re_path
from . import consumers

websocket_urlpatterns = [
    re_path(r'ws/chat/$', consumers.ChatConsumer.as_asgi()),
    re_path(r'ws/submission/(?P<submission_id>\d+)/$', consumers.SubmissionChatConsumer.as_asgi()),
]
