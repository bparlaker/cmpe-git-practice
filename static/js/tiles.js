// The base map for every map on the site.
// In the demo on 01.12 the OpenStreetMap tile server answered "403". Then I
// tried CARTO, but CARTO now answers with an "API KEY REQUIRED" picture
// (status 200, so Leaflet sees no error and cannot switch). Lesson: a broken
// tile server often still sends a picture, so "switch on error" is not enough.
// Now the default is the Esri street map (no key needed, with attribution),
// and a small button on the map switches to OpenStreetMap. One file, so all
// three maps (entry form, entry page, map page) behave the same.

function addBaseTiles(map) {
  const esri = L.tileLayer(
    "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}",
    {
      attribution: "Tiles &copy; Esri &mdash; Source: Esri, HERE, Garmin, USGS, &copy; OpenStreetMap contributors",
      maxZoom: 19,
    }
  );
  const osm = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    maxZoom: 19,
  });

  esri.addTo(map);
  // The user can switch if one of the two does not load.
  L.control.layers({ "Street map (Esri)": esri, OpenStreetMap: osm }, null, { position: "topright" }).addTo(map);
  return esri;
}
