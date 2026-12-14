from django.utils import timezone
from .models import Visitor, Attendance


def process_visitor_scan(visitor_code, user):

    try:
        visitor = Visitor.objects.get(
            visitor_code=visitor_code
        )

    except Visitor.DoesNotExist:
        return False, "Invalid visitor QR code."

    if visitor.status != 'Approved':
        return False, "Visitor is not approved."

    attendance, created = Attendance.objects.get_or_create(
        visitor=visitor
    )

    if attendance.check_in_time is None:

        attendance.check_in_time = timezone.now()
        attendance.checked_in_by = user

        attendance.save()

        return True, "Visitor check-in successful."

    elif attendance.check_out_time is None:

        attendance.check_out_time = timezone.now()
        attendance.checked_out_by = user

        attendance.save()

        return True, "Visitor check-out successful."

    else:

        return False, "Visitor has already checked out."