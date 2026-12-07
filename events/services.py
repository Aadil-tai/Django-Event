from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Booking, Event
import string


def book_event(user, event_id, seats=1):
    if seats < 1:
        raise ValidationError("You must book at least one seat.")

    with transaction.atomic():
        # Lock this event's row until the transaction ends
        event = Event.objects.select_for_update().get(pk=event_id)

        if event.start_time <= timezone.now():
            raise ValidationError("This event has already started.")

        if Booking.objects.filter(
            user=user, event=event, status=Booking.Status.CONFIRMED
        ).exists():
            raise ValidationError("You already have a booking for this event.")

        if seats > event.seats_remaining():
            raise ValidationError("Not enough seats available.")

        return Booking.objects.create(user=user, event=event, seats=seats)


def cancel_booking(booking_id, user):
    with transaction.atomic():
        booking = Booking.objects.select_for_update().get(
            pk=booking_id, user=user, status=Booking.Status.CONFIRMED
        )
        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])
        return booking


    import string

from .models import Seat


def generate_seats(event):
    seats = [
        Seat(
            event=event,
            row=string.ascii_uppercase[r],
            number=n
        )
        for r in range(event.rows)
        for n in range(1, event.seats_per_row + 1)
    ]

    Seat.objects.bulk_create(seats, ignore_conflicts=True)