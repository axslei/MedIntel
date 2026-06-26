/* ============================================================
   MedIntel — Leaflet Map (js/map.js)
   Initializes clinic map in the Clinics view
   ============================================================ */

let leafletMap = null;
let mapMarkers = [];

function initMap(clinics) {
  const mapEl = document.getElementById('clinic-map');
  if (!mapEl || typeof L === 'undefined') return;

  // Only init once
  if (!leafletMap) {
    leafletMap = L.map('clinic-map', {
      center: [43.238, 76.945], // Almaty default
      zoom: 11,
      zoomControl: true,
    });

    L.tileLayer('https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png', {
      attribution: '&copy; <a href="https://carto.com/">CARTO</a>',
      subdomains: 'abcd',
      maxZoom: 19,
    }).addTo(leafletMap);
  }

  // Clear old markers
  mapMarkers.forEach(m => m.remove());
  mapMarkers = [];

  // Custom icon
  const icon = L.divIcon({
    className: '',
    html: `<div style="
      width:32px; height:32px;
      background: linear-gradient(135deg, #3b82f6, #8b5cf6);
      border-radius: 50% 50% 50% 0;
      transform: rotate(-45deg);
      border: 2px solid rgba(255,255,255,0.3);
      box-shadow: 0 4px 12px rgba(59,130,246,0.5);
    "></div>`,
    iconSize: [32, 32],
    iconAnchor: [16, 32],
    popupAnchor: [0, -34],
  });

  const validClinics = clinics.filter(c => c.lat && c.lon);

  if (!validClinics.length) {
    // If no coords in DB, place fake markers around Almaty for demo
    const demoCoords = [
      [43.238, 76.945],
      [43.252, 76.912],
      [43.221, 76.978],
      [43.265, 76.930],
      [43.245, 77.002],
      [43.210, 76.955],
      [43.278, 76.948],
      [43.233, 76.882],
    ];

    clinics.slice(0, demoCoords.length).forEach((c, i) => {
      const [lat, lon] = demoCoords[i];
      const marker = L.marker([lat, lon], { icon })
        .bindPopup(buildPopup(c))
        .addTo(leafletMap);
      mapMarkers.push(marker);
    });
    leafletMap.setView([43.245, 76.942], 12);
    return;
  }

  validClinics.forEach(c => {
    const marker = L.marker([c.lat, c.lon], { icon })
      .bindPopup(buildPopup(c))
      .addTo(leafletMap);
    mapMarkers.push(marker);
  });

  // Fit bounds to all markers
  if (mapMarkers.length > 0) {
    const group = L.featureGroup(mapMarkers);
    leafletMap.fitBounds(group.getBounds().pad(0.15));
  }
}

function buildPopup(c) {
  return `
    <div style="font-family:'Inter',sans-serif; min-width:180px">
      <div style="font-weight:700; font-size:0.95rem; margin-bottom:6px; color:#1e293b">
        ${escHtmlMap(c.name)}
      </div>
      ${c.city ? `<div style="font-size:0.8rem; color:#64748b; margin-bottom:4px">📍 ${escHtmlMap(c.city)}</div>` : ''}
      ${c.address ? `<div style="font-size:0.78rem; color:#94a3b8; margin-bottom:6px">${escHtmlMap(c.address)}</div>` : ''}
      ${c.price_count ? `<div style="font-size:0.82rem; color:#3b82f6; font-weight:600">${c.price_count} услуг</div>` : ''}
      ${c.phone ? `<div style="font-size:0.78rem; color:#64748b; margin-top:4px">📞 ${escHtmlMap(c.phone)}</div>` : ''}
    </div>
  `;
}

function escHtmlMap(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

// Called after clinics are loaded
function updateMapWithClinics(clinics) {
  const mapSection = document.getElementById('map-section');
  if (mapSection) mapSection.style.display = 'block';

  // Small delay to ensure map container is visible
  setTimeout(() => {
    initMap(clinics);
    if (leafletMap) leafletMap.invalidateSize();
  }, 150);
}
