const ZONE_COLOURS = ['#6B8E9E', '#7A9E7E', '#9E8E7A', '#8E7A9E'];

export function createLayers(map) {
  const layers = {};
  const names = ['districts', 'zones', 'wells'];
  for (const n of names) layers[n] = null;

  async function load(name) {
    const r = await fetch('/data/' + name + '.geojson');
    return r.json();
  }

  async function toggle(name, on) {
    if (!on) {
      if (layers[name]) { map.removeLayer(layers[name]); layers[name] = null; }
      return;
    }
    if (layers[name]) return; // already on
    const geo = await load(name);
    let style = {};
    if (name === 'zones') {
      style = { color: '#5C6068', weight: 1, fillColor: '#9E8E7A', fillOpacity: 0.15 };
    } else if (name === 'districts') {
      style = { color: '#5C6068', weight: 1, fill: false, dashArray: '4,4' };
    } else if (name === 'wells') {
      style = { radius: 2, color: '#2F3237', fillOpacity: 0.6 };
    }
    const layer = L.geoJSON(geo, { style, pointToLayer: (f, ll) => L.circleMarker(ll, style) });
    layer.addTo(map);
    layers[name] = layer;
    return layer;
  }

  return { toggle, layers };
}

export function zoneColours() { return ZONE_COLOURS; }