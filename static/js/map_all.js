// The big map with all entries (FR-5.2), and the location search from the
// demo feedback: go to a place, then list only the entries in the visible area.

const points = JSON.parse(document.getElementById("points-data").textContent);
const allMap = L.map("all-map").setView([39.0, 35.0], 6);
addBaseTiles(allMap);

const markers = {};
const bounds = [];
points.forEach(function (p) {
  // I build the popup with DOM elements instead of an HTML string, so a
  // title with special characters cannot break the page.
  const popup = document.createElement("div");
  const link = document.createElement("a");
  link.href = p.url;
  link.textContent = p.title;
  link.className = "fw-semibold";
  popup.appendChild(link);
  popup.appendChild(document.createElement("br"));
  popup.appendChild(document.createTextNode(p.type + (p.place ? " · " + p.place : "")));
  markers[p.id] = L.marker([p.lat, p.lng]).addTo(allMap).bindPopup(popup);
  bounds.push([p.lat, p.lng]);
});

// "On the big map" on an entry page opens the map at that entry (?focus=id).
const focusId = new URLSearchParams(window.location.search).get("focus");
if (focusId && markers[focusId]) {
  allMap.setView(markers[focusId].getLatLng(), 9);
  markers[focusId].openPopup();
} else if (bounds.length > 1) {
  // Show all pins at once.
  allMap.fitBounds(bounds, { padding: [30, 30], maxZoom: 9 });
}

// The button always links to the search page with the visible area, and the
// line above the map says how many pins are inside.
const areaButton = document.getElementById("search-area");
const areaCount = document.getElementById("area-count");
function updateArea() {
  const b = allMap.getBounds();
  const area = [b.getSouth(), b.getWest(), b.getNorth(), b.getEast()].map((x) => x.toFixed(4)).join(",");
  areaButton.href = "/entries/?area=" + area;
  const inside = points.filter((p) => b.contains([p.lat, p.lng])).length;
  areaCount.textContent = inside + " of " + points.length + " entries are in the visible area.";
}
allMap.on("moveend", updateArea);
updateArea();

// Go to a place with OpenStreetMap's Nominatim. It returns a box for regions
// like "Cappadocia", so the map fits the whole region.
const placeInput = document.getElementById("map-place");
function goToPlace() {
  const text = placeInput.value.trim();
  if (!text) return;
  const url = "https://nominatim.openstreetmap.org/search?format=json&limit=1&q=" + encodeURIComponent(text);
  fetch(url)
    .then((response) => response.json())
    .then((results) => {
      if (results.length === 0) {
        areaCount.textContent = "I could not find \"" + text + "\". Try another name.";
        return;
      }
      const box = results[0].boundingbox.map(parseFloat); // [south, north, west, east]
      allMap.fitBounds([[box[0], box[2]], [box[1], box[3]]], { maxZoom: 11 });
    })
    .catch(() => {
      areaCount.textContent = "The place search is not available right now, move the map by hand.";
    });
}
document.getElementById("map-place-go").addEventListener("click", goToPlace);
placeInput.addEventListener("keydown", function (event) {
  if (event.key === "Enter") {
    event.preventDefault();
    goToPlace();
  }
});
