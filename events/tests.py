from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Event, Reservation


class EventHubAPITests(APITestCase):
    def setUp(self):
        self.event = Event.objects.create(
            title="PyCon India 2025",
            venue="NIMHANS Convention Centre, Bangalore",
            date="2025-09-20",
            total_seats=5,
            available_seats=5,
            status="upcoming",
        )
        self.completed_event = Event.objects.create(
            title="Past Conference",
            venue="Mumbai Hall",
            date="2025-01-01",
            total_seats=10,
            available_seats=10,
            status="completed",
        )

    def reservation_payload(self, **overrides):
        payload = {
            "event": self.event.id,
            "attendee_name": "Priya Sharma",
            "attendee_email": "priya@example.com",
            "seats_reserved": 2,
        }
        payload.update(overrides)
        return payload

    def test_create_event_and_list_with_reservations_count(self):
        response = self.client.post(
            reverse("event-list"),
            {
                "title": "DjangoCon India",
                "venue": "Bengaluru",
                "date": "2025-10-20",
                "total_seats": 50,
                "available_seats": 50,
                "status": "upcoming",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["reservations_count"], 0)
        self.assertEqual(self.client.get(reverse("event-list")).status_code, status.HTTP_200_OK)

    def test_filter_events_by_status_and_venue(self):
        status_response = self.client.get(reverse("event-list"), {"status": "completed"})
        venue_response = self.client.get(reverse("event-list"), {"venue": "nimhans"})

        self.assertEqual([event["id"] for event in status_response.data], [self.completed_event.id])
        self.assertEqual([event["id"] for event in venue_response.data], [self.event.id])

    def test_event_rejects_available_seats_above_total_seats(self):
        response = self.client.post(
            reverse("event-list"),
            {
                "title": "Invalid Event",
                "venue": "Delhi",
                "date": "2025-10-20",
                "total_seats": 10,
                "available_seats": 11,
                "status": "upcoming",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("non_field_errors", response.data)

    def test_reservation_deducts_seats_and_increments_count(self):
        response = self.client.post(
            reverse("reservation-list"), self.reservation_payload(), format="json"
        )

        self.event.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "confirmed")
        self.assertEqual(self.event.available_seats, 3)
        self.assertEqual(self.client.get(reverse("event-detail", args=[self.event.id])).data["reservations_count"], 1)

    def test_reservation_rejects_overbooking_and_invalid_event_status(self):
        overbooking = self.client.post(
            reverse("reservation-list"), self.reservation_payload(seats_reserved=6), format="json"
        )
        completed = self.client.post(
            reverse("reservation-list"),
            self.reservation_payload(event=self.completed_event.id),
            format="json",
        )

        self.assertEqual(overbooking.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Only 5 seat(s) available.", overbooking.data["non_field_errors"])
        self.assertEqual(completed.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("Cannot reserve seats for a completed event.", completed.data["non_field_errors"])

    def test_reservation_rejects_zero_seats(self):
        response = self.client.post(
            reverse("reservation-list"), self.reservation_payload(seats_reserved=0), format="json"
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("seats_reserved", response.data)

    def test_cancel_reservation_restores_seats_and_blocks_second_cancellation(self):
        reservation = Reservation.objects.create(
            event=self.event,
            attendee_name="Priya Sharma",
            attendee_email="priya@example.com",
            seats_reserved=2,
        )
        self.event.available_seats = 3
        self.event.save()

        response = self.client.post(reverse("reservation-cancel", args=[reservation.id]))
        repeat_response = self.client.post(reverse("reservation-cancel", args=[reservation.id]))

        self.event.refresh_from_db()
        reservation.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(reservation.status, "cancelled")
        self.assertEqual(self.event.available_seats, 5)
        self.assertEqual(repeat_response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(repeat_response.data["error"], "Already cancelled.")

    def test_filter_reservations_by_event_id(self):
        matching = Reservation.objects.create(
            event=self.event,
            attendee_name="Priya Sharma",
            attendee_email="priya@example.com",
            seats_reserved=1,
        )
        other = Reservation.objects.create(
            event=self.completed_event,
            attendee_name="Arjun Kumar",
            attendee_email="arjun@example.com",
            seats_reserved=1,
        )

        response = self.client.get(reverse("reservation-list"), {"event_id": self.event.id})

        self.assertEqual([reservation["id"] for reservation in response.data], [matching.id])
        self.assertNotIn(other.id, [reservation["id"] for reservation in response.data])
