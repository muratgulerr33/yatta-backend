from django.db import models
from django.conf import settings
from django.utils import timezone


class CallSession(models.Model):
    """
    Arama oturumu modeli.
    Aynı conversation'da aynı anda 2 çağrı çıkmasını engeller.
    """
    STATUS_CHOICES = [
        ('ringing', 'Ringing'),
        ('active', 'Active'),
        ('ended', 'Ended'),
        ('rejected', 'Rejected'),
    ]
    
    CALL_TYPE_CHOICES = [
        ('audio', 'Audio'),
        ('video', 'Video'),
    ]
    
    conversation = models.ForeignKey(
        'chat.Conversation',
        related_name='call_sessions',
        on_delete=models.CASCADE
    )
    call_type = models.CharField(max_length=10, choices=CALL_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ringing')
    call_id = models.CharField(max_length=100, unique=True, help_text="Unique call session ID")
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='calls_initiated',
        on_delete=models.CASCADE
    )
    accepted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        related_name='calls_accepted',
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['conversation', 'status']),
            models.Index(fields=['call_id']),
        ]
    
    def __str__(self):
        return f"Call {self.call_id} - {self.conversation.id} ({self.status})"
    
    def end_call(self):
        """Çağrıyı sonlandır"""
        self.status = 'ended'
        self.ended_at = timezone.now()
        self.save()
    
    def reject_call(self):
        """Çağrıyı reddet"""
        self.status = 'rejected'
        self.ended_at = timezone.now()
        self.save()
    
    def accept_call(self, user):
        """Çağrıyı kabul et"""
        self.status = 'active'
        self.accepted_by = user
        self.save()






