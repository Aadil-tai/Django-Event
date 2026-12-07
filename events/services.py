
import string

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Booking, BookingSeat, Event, Seat


def generate_seats(event):
    if event.rows > 26:
        raise ValidationError("A maximum of 26 seat rows is supported.")

    seats = [
        Seat(
            event=event,
            row=string.ascii_uppercase[r],
            number=n,
        )
        for r in range(event.rows)
        for n in range(1, event.seats_per_row + 1)
    ]

    Seat.objects.bulk_create(seats, ignore_conflicts=True)


def book_seats(user, event_id, seat_ids):
    seat_ids = list(set(seat_ids))

    if not seat_ids:
        raise ValidationError("Please select at least one seat.")

    try:
        with transaction.atomic():
            event = Event.objects.select_for_update().get(pk=event_id)

            if event.start_time <= timezone.now():
                raise ValidationError("This event has already started.")

            if Booking.objects.filter(
                user=user,
                event=event,
                status=Booking.Status.CONFIRMED,
            ).exists():
                raise ValidationError(
                    "You already have a booking for this event."
                )

            selected_seats = list(
                Seat.objects.select_for_update().filter(
                    event=event,
                    id__in=seat_ids,
                )
            )

            if len(selected_seats) != len(seat_ids):
                raise ValidationError(
                    "One or more selected seats are invalid."
                )

            already_booked = BookingSeat.objects.filter(
                seat__in=selected_seats,
                is_active=True,
            ).exists()

            if already_booked:
                raise ValidationError(
                    "One or more selected seats are already booked."
                )

            booking = Booking.objects.create(
                user=user,
                event=event,
                seats=len(selected_seats),
            )

            BookingSeat.objects.bulk_create([
                BookingSeat(booking=booking, seat=seat)
                for seat in selected_seats
            ])

            return booking

    except IntegrityError:
        raise ValidationError(
            "These seats are no longer available. Please select again."
        )


def book_event(user, event_id, seats=1):
    if seats < 1:
        raise ValidationError("You must book at least one seat.")

    with transaction.atomic():
        event = Event.objects.select_for_update().get(pk=event_id)

        if event.start_time <= timezone.now():
            raise ValidationError("This event has already started.")

        if Booking.objects.filter(
            user=user,
            event=event,
            status=Booking.Status.CONFIRMED,
        ).exists():
            raise ValidationError("You already have a booking for this event.")

        if seats > event.seats_remaining():
            raise ValidationError("Not enough seats available.")

        return Booking.objects.create(
            user=user,
            event=event,
            seats=seats,
        )


def cancel_booking(booking_id, user):
    with transaction.atomic():
        booking = Booking.objects.select_for_update().get(
            pk=booking_id,
            user=user,
            status=Booking.Status.CONFIRMED,
        )

        BookingSeat.objects.filter(
            booking=booking,
            is_active=True,
        ).update(is_active=False)

        booking.status = Booking.Status.CANCELLED
        booking.save(update_fields=["status"])

        return booking
