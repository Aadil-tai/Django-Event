from django.contrib import admin


from .models import Booking, Event

@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ("title", "venue", "start_time", "capacity", "organizer")
    list_filter = ("start_time",)
    search_fields = ("title", "venue")

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("user", "event", "seats", "status", "created_at")
    list_filter = ("status",)