# Megalai resorts Demo

This project now includes a simple Python backend and runs on port `3001`, not `8000`.

## Run the app

```powershell
python server.py
```

Then open:

```text
http://127.0.0.1:3001
```

## Included backend endpoints

- `GET /api/rooms`
- `GET /api/places`
- `GET /api/bookings`
- `POST /api/bookings`

## Notes

- The backend stores data in `resort.db` using SQLite.
- Nearby restaurants and viewpoints are seeded automatically on first run.
- Booking requests are validated and checked for overlapping room reservations.
