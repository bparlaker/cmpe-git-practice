// The base map for every map on the site.
// In the demo on 01.12 the OpenStreetMap tile server answered "403" again, so
// the map was empty. Now I use the CARTO "Voyager" tiles (made from
// OpenStreetMap data, free for small sites, with attribution) and switch to
// the OpenStreetMap tiles if CARTO fails. One file, so all three maps
// (entry form, entry page, map page) behave the same.

function addBaseTiles(map) {
  const carto = L.tileLayer("https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png", {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>',
    subdomains: "abcd",
    maxZoom: 19,
  });
  const osm = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    maxZoom: 19,
  });

  let errors = 0;
  carto.on("tileerror", function () {
    errors += 1;
    // A few broken tiles can happen, but many mean the server blocks us.
    if (errors === 4) {
      map.removeLayer(carto);
      osm.addTo(map);
    }
  });
  carto.addTo(map);
  return carto;
}
