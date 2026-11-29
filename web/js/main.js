import { parseHash } from './state.js';
const map = L.map('map').setView([30,76], 7);
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { attribution: '© OpenStreetMap contributors' }).addTo(map);
fetch('/data/study_area.geojson').then(r=>r.json()).then(g=>{ L.geoJSON(g).addTo(map); });
window.map = map;