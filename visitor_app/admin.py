from django.contrib import admin, messages
from django.utils.html import format_html

from .models import Visitor, Event, Attendance, ApplicationHistory
from .qr_utils import generate_visitor_qr


# ==========================================
# APPLICATION HISTORY INLINE
# ==========================================

class ApplicationHistoryInline(admin.TabularInline):

    model = ApplicationHistory
    fk_name = 'visitor'

    extra = 0
    can_delete = False

    fields = (
        'old_status',
        'new_status',
        'changed_by',
        'remarks',
        'created_at',
    )

    readonly_fields = (
        'old_status',
        'new_status',
        'changed_by',
        'remarks',
        'created_at',
    )

    ordering = ('-created_at',)

    show_change_link = False

    def has_add_permission(self, request, obj=None):
        return False


# ==========================================
# VISITOR ADMIN
# ==========================================

@admin.register(Visitor)
class VisitorAdmin(admin.ModelAdmin):

    inlines = [ApplicationHistoryInline]

    list_display = (
        'id',
        'name',
        'mobile',
        'event',
        'visit_date',
        'mobile_verified',
        'status',
        'qr_preview',
    )

    search_fields = ('name', 'mobile', 'email')

    list_filter = ('status', 'mobile_verified', 'visit_date')

    readonly_fields = ('qr_preview',)

    list_per_page = 10

    actions = ['approve_visitors', 'reject_visitors']

    @admin.display(description='QR Code')
    def qr_preview(self, obj):

        if obj and obj.qr_code:

            return format_html(
                '<img src="{}" width="120" height="120" />',
                obj.qr_code.url
            )

        return "QR code not generated"

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        if request.user.is_superuser:
            return queryset

        if request.user.groups.filter(name='Event Admin').exists():

            return queryset.filter(
                event__created_by=request.user
            )

        return queryset.none()

    def save_model(self, request, obj, form, change):

        old_status = None

        if change:

            old_status = Visitor.objects.get(
                pk=obj.pk
            ).status

        super().save_model(request, obj, form, change)

        if change and old_status != obj.status:

            ApplicationHistory.objects.create(
                visitor=obj,
                old_status=old_status,
                new_status=obj.status,
                changed_by=request.user,
                remarks="Status changed through Visitor Admin."
            )

    # --------------------------------------
    # APPROVE VISITORS
    # --------------------------------------

    @admin.action(description='Approve selected verified visitors')
    def approve_visitors(self, request, queryset):

        eligible_visitors = queryset.filter(
            mobile_verified=True,
            status='Pending'
        )

        count = 0

        for visitor in eligible_visitors:

            old_status = visitor.status

            visitor.status = 'Approved'

            visitor.save(update_fields=['status'])

            ApplicationHistory.objects.create(
                visitor=visitor,
                old_status=old_status,
                new_status='Approved',
                changed_by=request.user,
                remarks='Visitor approved by administrator.'
            )

            generate_visitor_qr(visitor)

            count += 1

        self.message_user(
            request,
            f'{count} visitor(s) approved.',
            messages.SUCCESS
        )

    # --------------------------------------
    # REJECT VISITORS
    # --------------------------------------

    @admin.action(description='Reject selected visitors')
    def reject_visitors(self, request, queryset):

        eligible_visitors = queryset.filter(
            status__in=['Pending', 'Approved']
        )

        count = 0

        for visitor in eligible_visitors:

            old_status = visitor.status

            visitor.status = 'Rejected'

            visitor.save(update_fields=['status'])

            ApplicationHistory.objects.create(
                visitor=visitor,
                old_status=old_status,
                new_status='Rejected',
                changed_by=request.user,
                remarks='Visitor rejected by administrator.'
            )

            count += 1

        self.message_user(
            request,
            f'{count} visitor(s) rejected.',
            messages.SUCCESS
        )


# ==========================================
# EVENT ADMIN
# ==========================================

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'event_name',
        'event_type',
        'venue',
        'start_date',
        'end_date',
        'created_by',
    )

    search_fields = ('event_name', 'venue')

    list_filter = ('event_type', 'start_date')

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        if request.user.is_superuser:
            return queryset

        if request.user.groups.filter(name='Event Admin').exists():

            return queryset.filter(
                created_by=request.user
            )

        return queryset.none()

    def get_exclude(self, request, obj=None):

        if not request.user.is_superuser:
            return ('created_by',)

        return super().get_exclude(request, obj)

    def save_model(self, request, obj, form, change):

        if not request.user.is_superuser:

            obj.created_by = request.user

        super().save_model(request, obj, form, change)


# ==========================================
# ATTENDANCE ADMIN
# ==========================================

@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'visitor',
        'check_in_time',
        'check_out_time',
        'checked_in_by',
        'checked_out_by',
    )

    search_fields = ('visitor__name', 'visitor__mobile')

    list_filter = ('check_in_time', 'check_out_time')

    list_per_page = 10

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        if request.user.is_superuser:
            return queryset

        if request.user.groups.filter(name='Event Admin').exists():

            return queryset.filter(
                visitor__event__created_by=request.user
            )

        return queryset.none()


# ==========================================
# APPLICATION HISTORY ADMIN
# ==========================================

@admin.register(ApplicationHistory)
class ApplicationHistoryAdmin(admin.ModelAdmin):

    list_display = (
        'visitor',
        'old_status',
        'new_status',
        'changed_by',
        'created_at',
    )

    list_filter = ('old_status', 'new_status', 'created_at')

    search_fields = (
        'visitor__name',
        'visitor__email',
        'visitor__mobile',
    )

    readonly_fields = (
        'visitor',
        'old_status',
        'new_status',
        'changed_by',
        'remarks',
        'created_at',
    )

    ordering = ('-created_at',)

    list_per_page = 20

    def get_queryset(self, request):

        queryset = super().get_queryset(request)

        if request.user.is_superuser:
            return queryset

        if request.user.groups.filter(name='Event Admin').exists():

            return queryset.filter(
                visitor__event__created_by=request.user
            )

        return queryset.none()

    def has_add_permission(self, request):

        return False

    def has_change_permission(self, request, obj=None):

        return False

    def has_delete_permission(self, request, obj=None):

        return False