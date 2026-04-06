const restaurantsGrid = document.getElementById("restaurantsGrid");
const viewpointsGrid = document.getElementById("viewpointsGrid");
const bookingForm = document.getElementById("bookingForm");
const bookingPreview = document.getElementById("bookingPreview");
const checkinInput = bookingForm.querySelector('input[name="checkin"]');
const checkoutInput = bookingForm.querySelector('input[name="checkout"]');
const roomTypeSelect = document.getElementById("roomTypeSelect");

const placeCardTemplate = document.getElementById("placeCardTemplate");

function buildQrUrl(url) {
  return `https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=${encodeURIComponent(url)}`;
}

function renderPlaceCard(place, container) {
  const fragment = placeCardTemplate.content.cloneNode(true);
  const card = fragment.querySelector(".place-card");
  const tag = fragment.querySelector(".tag");
  const distance = fragment.querySelector(".distance");
  const title = fragment.querySelector("h4");
  const description = fragment.querySelector(".description");
  const mapLink = fragment.querySelector(".map-link");
  const qrImage = fragment.querySelector("img");

  tag.textContent = place.type;
  distance.textContent = place.distance;
  title.textContent = place.name;
  description.textContent = place.description;
  mapLink.href = place.mapUrl;
  mapLink.textContent = "Open location in Maps";
  qrImage.src = buildQrUrl(place.mapUrl);
  qrImage.alt = `QR code for ${place.name}`;

  card.style.animation = "fadeUp 500ms ease forwards";
  container.appendChild(fragment);
}

function renderPlaces(places) {
  restaurantsGrid.innerHTML = "";
  viewpointsGrid.innerHTML = "";

  places
    .filter((place) => place.type === "Restaurant")
    .forEach((place) => renderPlaceCard(place, restaurantsGrid));

  places
    .filter((place) => place.type === "Viewpoint")
    .forEach((place) => renderPlaceCard(place, viewpointsGrid));
}

function formatDate(value) {
  if (!value) {
    return "Select date";
  }

  return new Date(value).toLocaleDateString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric"
  });
}

function updatePreview(statusMessage = "") {
  const formData = new FormData(bookingForm);
  const name = formData.get("name") || "Guest name";
  const email = formData.get("email") || "guest@email.com";
  const roomType = formData.get("roomType") || "Premium Valley Suite";
  const guests = formData.get("guests") || "2 Guests";
  const checkin = formatDate(formData.get("checkin"));
  const checkout = formatDate(formData.get("checkout"));
  const notes = formData.get("notes") || "No special notes yet.";

  bookingPreview.innerHTML = `
    <strong>${name}</strong>
    <p>${email}</p>
    <p><strong>Room:</strong> ${roomType}</p>
    <p><strong>Guests:</strong> ${guests}</p>
    <p><strong>Stay:</strong> ${checkin} to ${checkout}</p>
    <p><strong>Notes:</strong> ${notes}</p>
    ${statusMessage ? `<p><strong>Status:</strong> ${statusMessage}</p>` : ""}
  `;
}

function initializeDates() {
  const today = new Date().toISOString().split("T")[0];
  checkinInput.min = today;
  checkoutInput.min = today;
}

async function loadPlaces() {
  try {
    const response = await fetch("/api/places");
    if (!response.ok) {
      throw new Error("Could not load nearby places.");
    }

    const data = await response.json();
    renderPlaces(data.places);
  } catch (error) {
    restaurantsGrid.innerHTML = "<p>Nearby restaurants could not be loaded right now.</p>";
    viewpointsGrid.innerHTML = "<p>Nearby viewpoints could not be loaded right now.</p>";
  }
}

async function loadRooms() {
  try {
    const response = await fetch("/api/rooms");
    if (!response.ok) {
      throw new Error("Could not load rooms.");
    }

    const data = await response.json();
    roomTypeSelect.innerHTML = data.rooms
      .map((room) => `<option>${room.name}</option>`)
      .join("");
    updatePreview();
  } catch (error) {
    roomTypeSelect.innerHTML = "<option>Premium Valley Suite</option>";
  }
}

async function submitBooking(event) {
  event.preventDefault();
  updatePreview("Sending your booking request...");

  const payload = Object.fromEntries(new FormData(bookingForm).entries());

  try {
    const response = await fetch("/api/bookings", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      },
      body: JSON.stringify(payload)
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.error || "Booking request failed.");
    }

    updatePreview(`Booking request saved. Your reservation ID is ${result.booking.id}.`);
    bookingForm.reset();
    initializeDates();
  } catch (error) {
    updatePreview(error.message);
  }
}

checkinInput.addEventListener("change", () => {
  checkoutInput.min = checkinInput.value || checkinInput.min;
  if (checkoutInput.value && checkoutInput.value < checkinInput.value) {
    checkoutInput.value = checkinInput.value;
  }
  updatePreview();
});

bookingForm.addEventListener("input", () => updatePreview());
bookingForm.addEventListener("submit", submitBooking);

initializeDates();
updatePreview();
loadRooms();
loadPlaces();
