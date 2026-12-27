const SQUARE_METRES_PER_HECTARE = 10_000;
const HECTARES_PER_SQUARE_KILOMETRE = 100;

function areaText(layer) {
    const hectares = L.GeometryUtil.geodesicArea(layer.getLatLngs()[0]) / SQUARE_METRES_PER_HECTARE;
    const [value, unit] = hectares < HECTARES_PER_SQUARE_KILOMETRE
        ? [hectares, 'ha']
        : [hectares / HECTARES_PER_SQUARE_KILOMETRE, 'km²'];
    return `Çizilen alan: ${value.toLocaleString('tr-TR', { maximumFractionDigits: 1 })} ${unit}`;
}

/** Add a line that states the size of the drawn area. Returns the function that updates it. */
export function addAreaSize(map) {
    const control = L.control({ position: 'bottomright' });
    const line = L.DomUtil.create('div', 'area-size');
    line.setAttribute('aria-live', 'polite');
    line.hidden = true;
    control.onAdd = () => line;
    control.addTo(map);
    return layer => {
        line.hidden = !layer;
        line.textContent = layer ? areaText(layer) : '';
    };
}

/** Add a button that moves the map to the visitor. The position stays in the browser. */
export function addLocateButton(map) {
    const control = L.control({ position: 'topleft' });
    control.onAdd = () => {
        const bar = L.DomUtil.create('div', 'leaflet-bar');
        const button = L.DomUtil.create('button', 'locate-button', bar);
        button.type = 'button';
        button.title = 'Konumuma git';
        button.setAttribute('aria-label', button.title);
        L.DomEvent.disableClickPropagation(bar);
        button.addEventListener('click', () => map.locate({ setView: true, maxZoom: 15 }));
        return bar;
    };
    control.addTo(map);
    map.on('locationerror', () => {
        L.popup()
            .setLatLng(map.getCenter())
            .setContent('Konumunuz alınamadı. Tarayıcının konum iznini kontrol edin.')
            .openOn(map);
    });
}
