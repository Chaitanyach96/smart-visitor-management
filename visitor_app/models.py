import uuid

from django.db import models
from django.contrib.auth.models import User


# ==========================================
# VISITOR MODEL
# ==========================================

class Visitor(models.Model):

    STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Under Review', 'Under Review'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Changes Required', 'Changes Required'),
        ('Cancelled', 'Cancelled'),
        ('Expired', 'Expired'),
    ]

    visitor_code = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        editable=False
    )

    qr_code = models.ImageField(
        upload_to='visitor_qr_codes/',
        blank=True,
        null=True
    )

    name = models.CharField(max_length=100)
    mobile = models.CharField(max_length=15)
    email = models.EmailField()
    address = models.TextField()
    visit_purpose = models.CharField(max_length=200)

    event_name = models.CharField(max_length=150, blank=True)

    event = models.ForeignKey(
        'Event',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='visitors'
    )

    host_name = models.CharField(max_length=100)
    visit_date = models.DateField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='Pending'
    )

    # OTP Verification Fields

    mobile_verified = models.BooleanField(default=False)

    otp_hash = models.CharField(
        max_length=128,
        blank=True,
        null=True
    )

    otp_expires_at = models.DateTimeField(
        blank=True,
        null=True
    )

    otp_attempts = models.PositiveIntegerField(default=0)

    otp_last_sent_at = models.DateTimeField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


# ==========================================
# EVENT MODEL
# ==========================================

class Event(models.Model):

    EVENT_TYPES = [
        ('Conference', 'Conference'),
        ('Meeting', 'Meeting'),
        ('Marriage', 'Marriage'),
        ('College Event', 'College Event'),
        ('Other', 'Other'),
    ]

    event_name = models.CharField(max_length=150)

    event_type = models.CharField(
        max_length=50,
        choices=EVENT_TYPES
    )

    description = models.TextField()
    venue = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField()

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_events'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.event_name


# ==========================================
# ATTENDANCE MODEL
# ==========================================

class Attendance(models.Model):

    visitor = models.OneToOneField(
        Visitor,
        on_delete=models.CASCADE,
        related_name='attendance'
    )

    check_in_time = models.DateTimeField(
        null=True,
        blank=True
    )

    check_out_time = models.DateTimeField(
        null=True,
        blank=True
    )

    checked_in_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='visitor_check_ins'
    )

    checked_out_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='visitor_check_outs'
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Attendance - {self.visitor.name}"


# ==========================================
# APPLICATION HISTORY MODEL
# ==========================================

class ApplicationHistory(models.Model):

    visitor = models.ForeignKey(
        Visitor,
        on_delete=models.CASCADE,
        related_name='application_history'
    )

    old_status = models.CharField(
        max_length=20,
        blank=True
    )

    new_status = models.CharField(
        max_length=20,
        choices=Visitor.STATUS_CHOICES
    )

    changed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='application_status_changes'
    )

    remarks = models.TextField(
        blank=True,
        null=True
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return (
            f"{self.visitor.name}: "
            f"{self.old_status} -> {self.new_status}"
        )

    class Meta:
        ordering = ['-created_at']