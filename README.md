# EventHub

EventHub is a Django REST API for browsing events, reserving seats, and cancelling reservations.

## Run locally

```powershell
conda activate Airtribe
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The API is available at `http://127.0.0.1:8000/api/`.

## Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| GET, POST | `/api/events/` | List or create events. Filter with `?status=upcoming` and/or `?venue=bangalore`. |
| GET, PUT, PATCH, DELETE | `/api/events/{id}/` | Retrieve, update, or delete an event. |
| GET, POST | `/api/reservations/` | List or create reservations. Filter with `?event_id=1`. |
| GET, PUT, PATCH, DELETE | `/api/reservations/{id}/` | Retrieve, update, or delete a reservation. |
| POST | `/api/reservations/{id}/cancel/` | Cancel a confirmed reservation and restore its seats. |

## Sample requests

Create an event:

```json
POST /api/events/
{
  "title": "PyCon India 2025",
  "venue": "NIMHANS Convention Centre, Bangalore",
  "date": "2025-09-20",
  "total_seats": 500,
  "available_seats": 500,
  "status": "upcoming"
}
```

Reserve seats:

```json
POST /api/reservations/
{
  "event": 1,
  "attendee_name": "Priya Sharma",
  "attendee_email": "priya@example.com",
  "seats_reserved": 2
}
```

Cancel a reservation with `POST /api/reservations/1/cancel/` and no request body.

## Design decision

The reservation serializer deducts event seats in its `create()` method, while the cancel action restores them. This keeps each required seat update beside the matching reservation operation, as specified for the assignment.

## Postman screenshots to submit

Capture these after starting the server:

1. A successful reservation returning `201 Created`.
2. An overbooking attempt returning `400 Bad Request`.
3. A successful `POST /api/reservations/{id}/cancel/` response.
