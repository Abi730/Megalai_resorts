from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "resort.db"
HOST = "127.0.0.1"
PORT = 3001
STORAGE_MODE = "sqlite"
MEMORY_BOOKINGS: list[dict] = []

ROOMS = [
    ("Premium Valley Suite", 320),
    ("Garden Cottage", 240),
    ("Family Hill View Room", 410),
]

PLACES = [
    (
        "Restaurant",
        "Lake View Restaurant",
        "3.1 km away",
        "A relaxed Yercaud dining stop near the lake with family-friendly meals and local favorites.",
        "https://www.google.com/maps/search/?api=1&query=Lake+View+Restaurant+Yercaud",
    ),
    (
        "Restaurant",
        "Sweet Rascal",
        "3.4 km away",
        "A popular cafe-style stop in Yercaud for casual bites, desserts, and coffee.",
        "https://www.google.com/maps/search/?api=1&query=Sweet+Rascal+Yercaud",
    ),
    (
        "Restaurant",
        "Malar Restaurant",
        "2.8 km away",
        "A convenient nearby restaurant for South Indian meals and quick family dining.",
        "https://www.google.com/maps/search/?api=1&query=Malar+Restaurant+Yercaud",
    ),
    (
        "Viewpoint",
        "Karadiyur View Point",
        "7.5 km away",
        "A dramatic valley-facing lookout known for sweeping hills and cloud-filled views.",
        "https://www.google.com/maps/search/?api=1&query=Karadiyur+View+Point+Yercaud",
    ),
    (
        "Viewpoint",
        "Yercaud Lake",
        "3.2 km away",
        "A popular lake destination for boating, strolling, and relaxed family time in the center of Yercaud.",
        "https://www.google.com/maps/search/?api=1&query=Yercaud+Lake",
    ),
    (
        "Viewpoint",
        "Pagoda Point",
        "5.4 km away",
        "A scenic hilltop stop for sunrise views, photos, and a broad overlook of Salem.",
        "https://www.google.com/maps/search/?api=1&query=Pagoda+Point+Yercaud",
    ),
    (
        "Viewpoint",
        "Ladies Seat",
        "4.8 km away",
        "One of Yercaud's best known viewpoints with wide valley views and evening visits.",
        "https://www.google.com/maps/search/?api=1&query=Ladies+Seat+Yercaud",
    ),
    (
        "Viewpoint",
        "Gents Seat",
        "5.0 km away",
        "A nearby scenic stop often paired with Ladies Seat for a broader hill-station view circuit.",
        "https://www.google.com/maps/search/?api=1&query=Gents+Seat+Yercaud",
    ),
    (
        "Viewpoint",
        "Kiliyur Falls",
        "6.3 km away",
        "A well-known Yercaud attraction for nature lovers, trekking, and seasonal waterfall views.",
        "https://www.google.com/maps/search/?api=1&query=Kiliyur+Falls+Yercaud",
    ),
]


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database() -> None:
    global STORAGE_MODE

    try:
        with get_connection() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS rooms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL UNIQUE,
                    price_per_night INTEGER NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS places (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    distance TEXT NOT NULL,
                    description TEXT NOT NULL,
                    map_url TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    guest_name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    checkin_date TEXT NOT NULL,
                    checkout_date TEXT NOT NULL,
                    guests TEXT NOT NULL,
                    room_type TEXT NOT NULL,
                    notes TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            room_count = connection.execute("SELECT COUNT(*) FROM rooms").fetchone()[0]
            if room_count == 0:
                connection.executemany(
                    "INSERT INTO rooms (name, price_per_night) VALUES (?, ?)",
                    ROOMS,
                )

            places_count = connection.execute("SELECT COUNT(*) FROM places").fetchone()[0]
            if places_count == 0:
                connection.executemany(
                    """
                    INSERT INTO places (type, name, distance, description, map_url)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    PLACES,
                )
    except sqlite3.Error:
        STORAGE_MODE = "memory"


def get_seed_places() -> list[dict]:
    return [
        {
            "id": index,
            "type": place[0],
            "name": place[1],
            "distance": place[2],
            "description": place[3],
            "mapUrl": place[4],
        }
        for index, place in enumerate(PLACES, start=1)
    ]


def get_seed_rooms() -> list[dict]:
    return [
        {
            "id": index,
            "name": room[0],
            "pricePerNight": room[1],
        }
        for index, room in enumerate(ROOMS, start=1)
    ]


class ResortRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(BASE_DIR), **kwargs)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/places":
            self.handle_places(parsed.query)
            return
        if parsed.path == "/api/rooms":
            self.handle_rooms()
            return
        if parsed.path == "/api/bookings":
            self.handle_bookings_list()
            return
        super().do_GET()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == "/api/bookings":
            self.handle_booking_create()
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def handle_places(self, query_string: str) -> None:
        params = parse_qs(query_string)
        requested_type = params.get("type", [None])[0]

        if STORAGE_MODE == "sqlite":
            with get_connection() as connection:
                if requested_type:
                    rows = connection.execute(
                        """
                        SELECT id, type, name, distance, description, map_url
                        FROM places
                        WHERE type = ?
                        ORDER BY id
                        """,
                        (requested_type,),
                    ).fetchall()
                else:
                    rows = connection.execute(
                        """
                        SELECT id, type, name, distance, description, map_url
                        FROM places
                        ORDER BY id
                        """
                    ).fetchall()

            places = [
                {
                    "id": row["id"],
                    "type": row["type"],
                    "name": row["name"],
                    "distance": row["distance"],
                    "description": row["description"],
                    "mapUrl": row["map_url"],
                }
                for row in rows
            ]
        else:
            places = get_seed_places()
            if requested_type:
                places = [place for place in places if place["type"] == requested_type]

        self.send_json({"places": places})

    def handle_rooms(self) -> None:
        if STORAGE_MODE == "sqlite":
            with get_connection() as connection:
                rows = connection.execute(
                    """
                    SELECT id, name, price_per_night
                    FROM rooms
                    ORDER BY price_per_night ASC
                    """
                ).fetchall()

            rooms = [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "pricePerNight": row["price_per_night"],
                }
                for row in rows
            ]
        else:
            rooms = get_seed_rooms()

        self.send_json({"rooms": rooms})

    def handle_bookings_list(self) -> None:
        if STORAGE_MODE == "sqlite":
            with get_connection() as connection:
                rows = connection.execute(
                    """
                    SELECT id, guest_name, email, checkin_date, checkout_date, guests, room_type, notes, created_at
                    FROM bookings
                    ORDER BY created_at DESC
                    """
                ).fetchall()

            bookings = [
                {
                    "id": row["id"],
                    "guestName": row["guest_name"],
                    "email": row["email"],
                    "checkinDate": row["checkin_date"],
                    "checkoutDate": row["checkout_date"],
                    "guests": row["guests"],
                    "roomType": row["room_type"],
                    "notes": row["notes"],
                    "createdAt": row["created_at"],
                }
                for row in rows
            ]
        else:
            bookings = sorted(
                MEMORY_BOOKINGS,
                key=lambda booking: booking["createdAt"],
                reverse=True,
            )

        self.send_json({"bookings": bookings})

    def handle_booking_create(self) -> None:
        body = self.read_json_body()
        name = str(body.get("name", "")).strip()
        email = str(body.get("email", "")).strip()
        checkin = str(body.get("checkin", "")).strip()
        checkout = str(body.get("checkout", "")).strip()
        guests = str(body.get("guests", "")).strip()
        room_type = str(body.get("roomType", "")).strip()
        notes = str(body.get("notes", "")).strip()

        error = self.validate_booking(name, email, checkin, checkout, room_type)
        if error:
            self.send_json({"error": error}, status=HTTPStatus.BAD_REQUEST)
            return

        created_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"

        if STORAGE_MODE == "sqlite":
            with get_connection() as connection:
                overlapping_booking = connection.execute(
                    """
                    SELECT id
                    FROM bookings
                    WHERE room_type = ?
                      AND checkin_date < ?
                      AND checkout_date > ?
                    LIMIT 1
                    """,
                    (room_type, checkout, checkin),
                ).fetchone()

                if overlapping_booking:
                    self.send_json(
                        {"error": "That room is already booked for the selected dates."},
                        status=HTTPStatus.CONFLICT,
                    )
                    return

                cursor = connection.execute(
                    """
                    INSERT INTO bookings (
                        guest_name, email, checkin_date, checkout_date, guests, room_type, notes, created_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        name,
                        email,
                        checkin,
                        checkout,
                        guests or "2 Guests",
                        room_type,
                        notes,
                        created_at,
                    ),
                )
                booking_id = cursor.lastrowid
        else:
            overlapping_booking = next(
                (
                    booking
                    for booking in MEMORY_BOOKINGS
                    if booking["roomType"] == room_type
                    and booking["checkinDate"] < checkout
                    and booking["checkoutDate"] > checkin
                ),
                None,
            )
            if overlapping_booking:
                self.send_json(
                    {"error": "That room is already booked for the selected dates."},
                    status=HTTPStatus.CONFLICT,
                )
                return

            booking_id = len(MEMORY_BOOKINGS) + 1
            MEMORY_BOOKINGS.append(
                {
                    "id": booking_id,
                    "guestName": name,
                    "email": email,
                    "checkinDate": checkin,
                    "checkoutDate": checkout,
                    "guests": guests or "2 Guests",
                    "roomType": room_type,
                    "notes": notes,
                    "createdAt": created_at,
                }
            )

        self.send_json(
            {
                "message": "Booking saved successfully.",
                "booking": {
                    "id": booking_id,
                    "guestName": name,
                    "email": email,
                    "checkinDate": checkin,
                    "checkoutDate": checkout,
                    "guests": guests or "2 Guests",
                    "roomType": room_type,
                    "notes": notes,
                },
            },
            status=HTTPStatus.CREATED,
        )

    def validate_booking(
        self,
        name: str,
        email: str,
        checkin: str,
        checkout: str,
        room_type: str,
    ) -> str | None:
        if not name or not email or not checkin or not checkout or not room_type:
            return "Please complete all required booking fields."

        if "@" not in email:
            return "Please provide a valid email address."

        try:
            checkin_date = date.fromisoformat(checkin)
            checkout_date = date.fromisoformat(checkout)
        except ValueError:
            return "Please select valid booking dates."

        if checkin_date < date.today():
            return "Check-in date cannot be in the past."

        if checkout_date <= checkin_date:
            return "Check-out must be after check-in."

        if STORAGE_MODE == "sqlite":
            with get_connection() as connection:
                room = connection.execute(
                    "SELECT id FROM rooms WHERE name = ?",
                    (room_type,),
                ).fetchone()
            room_exists = room is not None
        else:
            room_exists = any(room_name == room_type for room_name, _price in ROOMS)

        if not room_exists:
            return "Selected room type does not exist."

        return None

    def read_json_body(self) -> dict:
        content_length = int(self.headers.get("Content-Length", "0"))
        raw_body = self.rfile.read(content_length) if content_length else b"{}"
        try:
            return json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            return {}

    def send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run() -> None:
    initialize_database()
    server = ThreadingHTTPServer((HOST, PORT), ResortRequestHandler)
    print(f"Resort server running at http://{HOST}:{PORT} using {STORAGE_MODE} storage")
    server.serve_forever()


if __name__ == "__main__":
    run()
