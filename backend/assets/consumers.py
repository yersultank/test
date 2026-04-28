import json
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth.models import AnonymousUser
from .models import ChatMessage, SubmissionComment, Submission, Notification


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope.get('user')
        if not user or isinstance(user, AnonymousUser):
            await self.close()
            return
        self.user = user

        query = self.scope.get('query_string', b'').decode()
        params = dict(p.split('=') for p in query.split('&') if '=' in p)
        other_id = params.get('other_id')

        if other_id:
            try:
                other_id = int(other_id)
            except ValueError:
                await self.close()
                return
            self.room_group = f'chat_{min(user.id, other_id)}_{max(user.id, other_id)}'
        else:
            # Student connecting without other_id — find admin
            admin = await self._get_admin()
            if admin:
                self.room_group = f'chat_{min(user.id, admin.id)}_{max(user.id, admin.id)}'
            else:
                await self.close()
                return

        await self.channel_layer.group_add(self.room_group, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group'):
            await self.channel_layer.group_discard(self.room_group, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        text = data.get('text', '')
        recipient_id = data.get('recipient_id')

        if not recipient_id:
            return

        msg = await self._save_message(self.user.id, int(recipient_id), text)
        await self.channel_layer.group_send(
            self.room_group,
            {
                'type': 'chat_message',
                'id': msg.id,
                'sender_id': self.user.id,
                'sender_name': self.user.username,
                'text': text,
                'file_url': None,
                'created_at': msg.created_at.isoformat(),
            }
        )

        # Notify recipient if student
        await self._notify_if_student(int(recipient_id), self.user.username)

    async def chat_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message',
            'id': event['id'],
            'sender_id': event['sender_id'],
            'sender_name': event['sender_name'],
            'text': event['text'],
            'file_url': event.get('file_url'),
            'created_at': event['created_at'],
        }))

    @database_sync_to_async
    def _save_message(self, sender_id, recipient_id, text):
        from django.contrib.auth.models import User
        return ChatMessage.objects.create(
            sender_id=sender_id,
            recipient_id=recipient_id,
            text=text,
        )

    @database_sync_to_async
    def _get_admin(self):
        from django.contrib.auth.models import User
        return User.objects.filter(is_staff=True).first()

    @database_sync_to_async
    def _notify_if_student(self, recipient_id, sender_name):
        from django.contrib.auth.models import User
        try:
            recipient = User.objects.get(pk=recipient_id)
            if not recipient.is_staff:
                Notification.objects.create(
                    user=recipient,
                    type='chat',
                    text=f'New message from {sender_name}',
                    link='/student/chat',
                )
        except User.DoesNotExist:
            pass


class SubmissionChatConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        user = self.scope.get('user')
        if not user or isinstance(user, AnonymousUser):
            await self.close()
            return
        self.user = user
        self.submission_id = self.scope['url_route']['kwargs']['submission_id']

        allowed = await self._check_access(int(self.submission_id))
        if not allowed:
            await self.close()
            return

        self.room_group = f'submission_{self.submission_id}'
        await self.channel_layer.group_add(self.room_group, self.channel_name)
        await self.accept()

    async def disconnect(self, close_code):
        if hasattr(self, 'room_group'):
            await self.channel_layer.group_discard(self.room_group, self.channel_name)

    async def receive(self, text_data):
        data = json.loads(text_data)
        text = data.get('text', '')
        comment = await self._save_comment(int(self.submission_id), self.user.id, text)
        await self.channel_layer.group_send(
            self.room_group,
            {
                'type': 'submission_message',
                'id': comment.id,
                'sender_id': self.user.id,
                'sender_name': self.user.username,
                'text': text,
                'created_at': comment.created_at.isoformat(),
            }
        )

    async def submission_message(self, event):
        await self.send(text_data=json.dumps({
            'type': 'message',
            'id': event['id'],
            'sender_id': event['sender_id'],
            'sender_name': event['sender_name'],
            'text': event['text'],
            'created_at': event['created_at'],
        }))

    @database_sync_to_async
    def _check_access(self, submission_id):
        try:
            sub = Submission.objects.get(pk=submission_id)
            return self.user.is_staff or sub.student_id == self.user.id
        except Submission.DoesNotExist:
            return False

    @database_sync_to_async
    def _save_comment(self, submission_id, sender_id, text):
        return SubmissionComment.objects.create(
            submission_id=submission_id,
            sender_id=sender_id,
            text=text,
        )
