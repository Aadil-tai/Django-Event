from django.conf import settings
from django.db import models


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    venue = models.CharField(max_length=200)
    start_time = models.DateTimeField()
    capacity = models.PositiveIntegerField(editable=False, default=0)
    price = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    rows = models.PositiveSmallIntegerField(default=5)
    seats_per_row = models.PositiveSmallIntegerField(default=10)
    organizer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="events",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["start_time"]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        self.capacity = self.rows * self.seats_per_row
        super().save(*args, **kwargs)

    def seats_taken(self):
        result = self.bookings.filter(
            status=Booking.Status.CONFIRMED
        ).aggregate(total=models.Sum("seats"))
        return result["total"] or 0

    def seats_remaining(self):
        return self.capacity - self.seats_taken()


class Booking(models.Model):
    class Status(models.TextChoices):
        CONFIRMED = "confirmed", "Confirmed"
        CANCELLED = "cancelled", "Cancelled"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    event = models.ForeignKey(
        Event,
        on_delete=models.CASCADE,
        related_name="bookings",
    )
    seats = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.CONFIRMED
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "event"],
                condition=models.Q(status="confirmed"),
                name="unique_confirmed_booking_per_user_event",
            ),
            models.CheckConstraint(
                condition=models.Q(seats__gte=1),
                name="booking_seats_at_least_one",
            ),
        ]

    def __str__(self):
        return f"{self.user} -> {self.event} ({self.seats})"


class Seat(models.Model):
    event = models.ForeignKey(
        Event, on_delete=models.CASCADE, related_name="seat_map"
    )
    row = models.CharField(max_length=2)  # "A", "B", ...
    number = models.PositiveSmallIntegerField()  # 1, 2, ...

    class Meta:
        ordering = ["row", "number"]
        constraints = [
            models.UniqueConstraint(
                fields=["event", "row", "number"], name="unique_seat_per_event"
            )
        ]

    @property
    def label(self):
        return f"{self.row}{self.number}"

    def __str__(self):
        return f"{self.event} - {self.label}"


class BookingSeat(models.Model):
    booking = models.ForeignKey(
        Booking, on_delete=models.CASCADE, related_name="booked_seats"
    )
    seat = models.ForeignKey(Seat, on_delete=models.CASCADE, related_name="bookings")
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["seat"],
                condition=models.Q(is_active=True),
                name="one_active_booking_per_seat",
            )
        ]