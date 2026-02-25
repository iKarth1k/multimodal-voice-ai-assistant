from django.db import models
from django.utils import timezone

class ChatMessage(models.Model):
    session_id = models.CharField(max_length=255, db_index=True)
    role = models.CharField(max_length=20)  # 'user' or 'assistant'
    text_content = models.TextField()
    audio_url = models.CharField(max_length=500, null=True, blank=True)
    language = models.CharField(max_length=10, default='en')
    timestamp = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"{self.session_id} - {self.role} - {self.timestamp}"
