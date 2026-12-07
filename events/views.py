from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.db.models import F, Q, Sum
from django.db.models.functions import Coalesce
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Event
from .services import book_event


def event_list(request):
    events = (
        Event.objects.filter(start_time__gt=timezone.now())
        .select_related("organizer")
        .annotate(
            taken=Coalesce(
                Sum("bookings__seats", filter=Q(bookings__status="confirmed")), 0
            )
        )
        .annotate(remaining=F("capacity") - F("taken"))
    )
    return render(request, "events/event_list.html", {"events": events})


def event_detail(request, pk):
    event = get_object_or_404(Event.objects.select_related("organizer"), pk=pk)
    return render(request, "events/event_detail.html", {"event": event})


@login_required
@require_POST
def book(request, pk):
    try:
        seats = int(request.POST.get("seats", 1))
        book_event(request.user, pk, seats)
        messages.success(request, "Booking confirmed!")
    except (ValueError, ValidationError) as e:
        msg = e.messages[0] if isinstance(e, ValidationError) else "Enter a valid number of seats."
        messages.error(request, msg)
    return redirect("event_detail", pk=pk)