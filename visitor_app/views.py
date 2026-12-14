from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse, FileResponse
from django.db.models import Q, Count

from openpyxl import Workbook

from .forms import VisitorForm, OTPVerificationForm
from .models import Visitor, Attendance, Event
from .otp_utils import issue_otp, verify_visitor_otp
from .attendance_utils import process_visitor_scan


# ==========================================
# HOME PAGE
# ==========================================

def home(request):
    return render(request, 'visitor_app/home.html')


# ==========================================
# VISITOR REGISTRATION
# ==========================================

def register_visitor(request):

    if request.method == 'POST':

        form = VisitorForm(request.POST)

        if form.is_valid():

            visitor = form.save(commit=False)

            visitor.status = 'Unverified'
            visitor.mobile_verified = False
            visitor.save()

            success, result = issue_otp(visitor)

            if success:

                # Development testing only
                print("--------------------------------")
                print("VISITOR ID:", visitor.id)
                print("TEST OTP:", result)
                print("--------------------------------")

                return redirect(
                    'verify_otp',
                    visitor_id=visitor.id
                )

            visitor.delete()

            messages.error(
                request,
                'OTP could not be generated. Please try again.'
            )

    else:
        form = VisitorForm()

    return render(
        request,
        'visitor_app/register.html',
        {'form': form}
    )


# ==========================================
# OTP VERIFICATION
# ==========================================

def verify_otp(request, visitor_id):

    visitor = get_object_or_404(
        Visitor,
        id=visitor_id
    )

    if request.method == 'POST':

        form = OTPVerificationForm(request.POST)

        if form.is_valid():

            entered_otp = form.cleaned_data['otp']

            result = verify_visitor_otp(
                visitor,
                entered_otp
            )

            if result == 'verified':

                visitor.status = 'Pending'
                visitor.save()

                messages.success(
                    request,
                    'Mobile number verified successfully!'
                )

                return redirect('home')

            messages.error(
                request,
                f'OTP verification failed: {result}'
            )

    else:
        form = OTPVerificationForm()

    return render(
        request,
        'visitor_app/verify_otp.html',
        {
            'form': form,
            'visitor': visitor
        }
    )


# ==========================================
# QR CODE SCANNING AND ATTENDANCE
# ==========================================

@login_required
def scan_visitor(request):

    if not request.user.is_superuser and not request.user.groups.filter(
        name='Security Staff'
    ).exists():
        raise PermissionDenied

    if request.method == 'POST':

        visitor_code = request.POST.get(
            'visitor_code',
            ''
        ).strip()

        if not visitor_code:

            messages.error(
                request,
                'Please enter a visitor QR code.'
            )

            return redirect('scan_visitor')

        success, message = process_visitor_scan(
            visitor_code,
            request.user
        )

        if success:

            messages.success(
                request,
                message
            )

        else:

            messages.error(
                request,
                message
            )

        return redirect('scan_visitor')

    return render(
        request,
        'visitor_app/scan_visitor.html'
    )


# ==========================================
# DASHBOARD
# ==========================================

@login_required
def dashboard(request):

    if not request.user.is_superuser and not request.user.groups.filter(
        name='Event Admin'
    ).exists():
        raise PermissionDenied

    visitors = Visitor.objects.all()

    # Event Admin can see only their own event visitors
    if not request.user.is_superuser:
        visitors = visitors.filter(
            event__created_by=request.user
        )

    # Visitor statistics
    total_visitors = visitors.count()

    pending_visitors = visitors.filter(
        status='Pending'
    ).count()

    approved_visitors = visitors.filter(
        status='Approved'
    ).count()

    rejected_visitors = visitors.filter(
        status='Rejected'
    ).count()

    # Attendance statistics
    attendance = Attendance.objects.filter(
        visitor__in=visitors
    )

    currently_inside = attendance.filter(
        check_in_time__isnull=False,
        check_out_time__isnull=True
    ).count()

    completed_visits = attendance.filter(
        check_out_time__isnull=False
    ).count()

    # Event-wise visitor statistics
    event_stats = list(
        visitors.values('event__event_name')
        .annotate(total=Count('id'))
        .order_by('event__event_name')
    )

    # Dashboard data
    context = {
        'total_visitors': total_visitors,
        'pending_visitors': pending_visitors,
        'approved_visitors': approved_visitors,
        'rejected_visitors': rejected_visitors,
        'currently_inside': currently_inside,
        'completed_visits': completed_visits,
        'event_stats': event_stats,
    }

    return render(
        request,
        'visitor_app/dashboard.html',
        context
    )


# ==========================================
# VISITOR LIST AND FILTERS
# ==========================================

@login_required
def visitor_list(request):

    if not request.user.is_superuser and not request.user.groups.filter(
        name='Event Admin'
    ).exists():
        raise PermissionDenied

    visitors = Visitor.objects.select_related('event').all()

    events = Event.objects.all()

    # Event Admin can see only their own event visitors
    if not request.user.is_superuser:

        visitors = visitors.filter(
            event__created_by=request.user
        )

        events = events.filter(
            created_by=request.user
        )

    # Search by name, mobile number or email
    search_query = request.GET.get('q', '').strip()

    if search_query:

        visitors = visitors.filter(
            Q(name__icontains=search_query) |
            Q(mobile__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    # Filter by visitor status
    status = request.GET.get('status', '')

    if status:
        visitors = visitors.filter(
            status=status
        )

    # Filter by event
    event_id = request.GET.get('event', '')

    if event_id:
        visitors = visitors.filter(
            event_id=event_id
        )

    # Filter by visit date
    visit_date = request.GET.get('visit_date', '')

    if visit_date:
        visitors = visitors.filter(
            visit_date=visit_date
        )

    context = {
        'visitors': visitors,
        'events': events,
        'search_query': search_query,
        'selected_status': status,
        'selected_event': event_id,
        'selected_date': visit_date,
    }

    return render(
        request,
        'visitor_app/visitor_list.html',
        context
    )


# ==========================================
# EXPORT VISITOR DETAILS TO EXCEL
# ==========================================

@login_required
def export_visitors_excel(request):

    if not request.user.is_superuser and not request.user.groups.filter(
        name='Event Admin'
    ).exists():
        raise PermissionDenied

    visitors = Visitor.objects.select_related('event').all()

    # Event Admin can export only their own event visitors
    if not request.user.is_superuser:

        visitors = visitors.filter(
            event__created_by=request.user
        )

    # Apply the same search filters
    search_query = request.GET.get('q', '').strip()
    status = request.GET.get('status', '')
    event_id = request.GET.get('event', '')
    visit_date = request.GET.get('visit_date', '')

    if search_query:

        visitors = visitors.filter(
            Q(name__icontains=search_query) |
            Q(mobile__icontains=search_query) |
            Q(email__icontains=search_query)
        )

    if status:
        visitors = visitors.filter(
            status=status
        )

    if event_id:
        visitors = visitors.filter(
            event_id=event_id
        )

    if visit_date:
        visitors = visitors.filter(
            visit_date=visit_date
        )

    # Create Excel workbook
    workbook = Workbook()

    worksheet = workbook.active
    worksheet.title = "Visitor Reports"

    # Add headings
    headers = [
        'Visitor ID',
        'Name',
        'Mobile',
        'Email',
        'Address',
        'Purpose',
        'Event',
        'Visit Date',
        'Status'
    ]

    worksheet.append(headers)

    # Add visitor records
    for visitor in visitors:

        worksheet.append([
            visitor.id,
            visitor.name,
            visitor.mobile,
            visitor.email,
            visitor.address,
            visitor.visit_purpose,
            visitor.event.event_name if visitor.event else '',
            str(visitor.visit_date),
            visitor.status
        ])

    # Create downloadable Excel response
    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

    response['Content-Disposition'] = (
        'attachment; filename="visitor_report.xlsx"'
    )

    workbook.save(response)

    return response
# ==========================================
# DOWNLOAD VISITOR QR CODE
# ==========================================

@login_required
def download_visitor_qr(request, visitor_id):

    if not request.user.is_superuser and not request.user.groups.filter(
        name='Event Admin'
    ).exists():
        raise PermissionDenied

    visitor = get_object_or_404(
        Visitor,
        id=visitor_id
    )

    # Event Admin can download QR codes only for their own events
    if not request.user.is_superuser:
        if visitor.event.created_by != request.user:
            raise PermissionDenied

    # QR code is available only for approved visitors
    if visitor.status != 'Approved':
        messages.error(
            request,
            'QR code is available only for approved visitors.'
        )
        return redirect('visitor_list')

    if not visitor.qr_code:
        messages.error(
            request,
            'QR code has not been generated yet.'
        )
        return redirect('visitor_list')

    return FileResponse(
        visitor.qr_code.open('rb'),
        as_attachment=True,
        filename=f'visitor_{visitor.id}_QR.png'
    )
