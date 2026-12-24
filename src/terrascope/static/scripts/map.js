import { translateDrawTools } from './draw_texts.js';
import { ResultLayers } from './result_layers.js';

const CDN = 'https://cdnjs.cloudflare.com/ajax/libs';
const TURKEY = [39, 35];
const OUTLINE = { color: '#0b231c', weight: 2 };

const STYLESHEETS = [
    {
        href: `${CDN}/leaflet/1.9.4/leaflet.min.css`,
        integrity: 'sha512-h9FcoyWjHcOcmEVkxOfTLnmZFWIH0iZhZT1H2TbOq55xssQGEJHEaIm+PgoUaZbRvQTNTluNOEfb1ZRy6D3BOw==',
    },
    {
        href: `${CDN}/leaflet.draw/1.0.4/leaflet.draw.css`,
        integrity: 'sha512-gc3xjCmIy673V6MyOAZhIW93xhM9ei1I+gLbmFjUHIjocENRsLX/QUE1htk5q1XV2D/iie/VQ8DXI6Vu8bexvQ==',
    },
];

// Leaflet.draw extends the global that Leaflet creates, so the order matters.
const LIBRARIES = [
    {
        src: `${CDN}/leaflet/1.9.4/leaflet.min.js`,
        integrity: 'sha512-puJW3E/qXDqYp9IfhAI54BJEaWIfloJ7JWs7OeD5i6ruC9JZL1gERT1wjtwXFlh7CjE7ZJ+/vcRZRkIYIb6p4g==',
    },
    {
        src: `${CDN}/leaflet.draw/1.0.4/leaflet.draw.js`,
        integrity: 'sha512-ozq8xQKq6urvuU6jNgkfqAmT7jKN2XumbrX1JiB3TnF7tI48DPI4Gy1GXKD/V3EExgAs1V+pRO7vwtS1LHg0Gw==',
    },
];

const areaInput = document.getElementById('bbox');

let drawnItems = null;
let results = null;

/** Return the drawn area as `{ bbox, geometry }`, or null when nothing is drawn. */
export function selectedArea() {
    if (!areaInput.value) {
        return null;
    }
    const { geometry } = areaInput.dataset;
    return {
        bbox: areaInput.value.split(',').map(Number),
        geometry: geometry ? JSON.parse(geometry) : null,
    };
}

/** Replace the drawn area with a GeoJSON polygon. */
export function drawArea(geometry) {
    if (!drawnItems) {
        return;
    }
    const [layer] = L.geoJSON(geometry, { style: OUTLINE }).getLayers();
    drawnItems.clearLayers();
    drawnItems.addLayer(layer);
    setArea(layer);
}

/** Show the maps of an analysis at the place they describe. */
export function showLayers(bbox, layers) {
    results?.show(bbox, layers);
    // The fill would tint the colours of the result.
    drawnItems?.setStyle({ fillOpacity: 0 });
}

/** Remove the maps of an earlier analysis. */
export function clearLayers() {
    results?.clear();
    drawnItems?.setStyle({ fillOpacity: 0.2 });
}

function setArea(layer) {
    clearLayers();
    if (!layer) {
        areaInput.value = '';
        delete areaInput.dataset.geometry;
        return;
    }
    areaInput.value = layer.getBounds().toBBoxString();
    areaInput.dataset.geometry = JSON.stringify(layer.toGeoJSON().geometry);
}

function appendToHead(tag, attributes) {
    return new Promise((resolve, reject) => {
        const element = Object.assign(document.createElement(tag), {
            crossOrigin: 'anonymous',
            ...attributes,
        });
        element.addEventListener('load', resolve);
        element.addEventListener('error', () => reject(new Error('Harita kitaplığı yüklenemedi.')));
        document.head.append(element);
    });
}

async function loadLeaflet() {
    const styles = STYLESHEETS.map(sheet => appendToHead('link', { rel: 'stylesheet', ...sheet }));
    for (const library of LIBRARIES) {
        await appendToHead('script', library);
    }
    await Promise.all(styles);
}

function createMap() {
    const map = L.map('map').setView(TURKEY, 6);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 18,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    }).addTo(map);

    results = new ResultLayers(map);
    drawnItems = new L.FeatureGroup().addTo(map);
    translateDrawTools();
    map.addControl(new L.Control.Draw({
        draw: {
            polygon: { shapeOptions: OUTLINE },
            polyline: false,
            rectangle: { shapeOptions: OUTLINE },
            circle: false,
            marker: false,
            circlemarker: false,
        },
        edit: { featureGroup: drawnItems },
    }));

    map.on(L.Draw.Event.CREATED, ({ layer }) => {
        drawnItems.clearLayers();
        drawnItems.addLayer(layer);
        setArea(layer);
    });
    map.on(L.Draw.Event.EDITED, ({ layers }) => layers.eachLayer(setArea));
    map.on(L.Draw.Event.DELETED, () => setArea(drawnItems.getLayers()[0]));
}

loadLeaflet().then(createMap).catch(error => {
    console.error(error);
    document.getElementById('map').textContent = 'Harita yüklenemedi. Sayfayı yenileyip tekrar deneyin.';
});
