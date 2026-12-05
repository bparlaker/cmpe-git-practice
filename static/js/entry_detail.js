// The small scripts of the entry page: the map, the photo gallery with zoom
// and the "Copy link" button.

// A read only map with one pin for this entry (FR-5.2).
const box = document.getElementById("detail-map");
const point = [parseFloat(box.dataset.lat), parseFloat(box.dataset.lng)];
const detailMap = L.map("detail-map", { scrollWheelZoom: false }).setView(point, 8);
addBaseTiles(detailMap);
L.marker(point).addTo(detailMap);

// A click on a small photo shows it as the big one.
const mainPhoto = document.getElementById("main-photo");
document.querySelectorAll(".gallery-thumbs img").forEach(function (thumb) {
  thumb.addEventListener("click", function () {
    mainPhoto.src = thumb.dataset.full;
    mainPhoto.alt = thumb.alt;
    document.getElementById("photo-caption").textContent = thumb.dataset.caption;
    document.querySelectorAll(".gallery-thumbs img").forEach((t) => t.classList.remove("active"));
    thumb.classList.add("active");
  });
});

// Zoom: the photo in the window can be made bigger or smaller (demo feedback).
const zoomPhoto = document.getElementById("zoom-photo");
let scale = 1;
function setScale(value) {
  scale = Math.min(4, Math.max(0.5, value));
  zoomPhoto.style.transform = "scale(" + scale + ")";
  document.getElementById("zoom-reset").textContent = Math.round(scale * 100) + "%";
}
const modal = document.getElementById("zoom-modal");
modal.addEventListener("show.bs.modal", function () {
  if (mainPhoto) {
    zoomPhoto.src = mainPhoto.src;
    zoomPhoto.alt = mainPhoto.alt;
  }
  setScale(1);
});
document.getElementById("zoom-in").addEventListener("click", () => setScale(scale + 0.25));
document.getElementById("zoom-out").addEventListener("click", () => setScale(scale - 0.25));
document.getElementById("zoom-reset").addEventListener("click", () => setScale(1));
zoomPhoto.addEventListener("wheel", function (event) {
  event.preventDefault();
  setScale(scale + (event.deltaY < 0 ? 0.15 : -0.15));
});

// Copy the address of this entry, to share it.
document.getElementById("copy-link").addEventListener("click", function () {
  const button = this;
  navigator.clipboard.writeText(window.location.href).then(function () {
    button.innerHTML = '<i class="bi bi-check2 me-1"></i>Copied';
  });
});
