const EOX = 'https://{s}.tiles.maps.eox.at/wmts/1.0.0';
const EOX_OPTIONS = { subdomains: 'abcde', maxZoom: 18 };
const OSM_CREDIT = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors';
const STORAGE_KEY = 'terrascope.baseMap';

function streetMap() {
    return L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 18,
        className: 'street-tiles',
        attribution: OSM_CREDIT,
    });
}

function satelliteMap() {
    const imagery = L.tileLayer(`${EOX}/s2cloudless-2025_3857/default/g/{z}/{y}/{x}.jpg`, {
        ...EOX_OPTIONS,
        // The mosaic has 10 m pixels. Closer tiles only repeat them.
        maxNativeZoom: 15,
        attribution: '<a href="https://cloudless.eox.at">EOxCloudless</a> by EOX IT Services GmbH '
            + '(Contains modified Copernicus Sentinel data 2025)',
    });
    const names = L.tileLayer(`${EOX}/overlay_bright_3857/default/g/{z}/{y}/{x}.png`, {
        ...EOX_OPTIONS,
        // The service has no closer tiles, and enlarged names would cover the fields.
        maxZoom: 14,
        attribution: `${OSM_CREDIT}, rendering &copy; <a href="https://maps.eox.at">EOX</a>`,
    });
    return L.layerGroup([imagery, names]);
}

/** Add the satellite and street maps with a switch. The choice is kept for the next page. */
export function addBaseMaps(map) {
    const maps = { Uydu: satelliteMap(), Harita: streetMap() };
    (maps[localStorage.getItem(STORAGE_KEY)] ?? maps.Uydu).addTo(map);
    L.control.layers(maps, null, { collapsed: false, position: 'bottomright' }).addTo(map);
    map.on('baselayerchange', ({ name }) => localStorage.setItem(STORAGE_KEY, name));
}
