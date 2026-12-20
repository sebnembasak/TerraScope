function drawnGeometry() {
    var input = document.getElementById('bbox');
    return input && input.dataset.geometry ? JSON.parse(input.dataset.geometry) : null;
}

function loadScript(src, callback) {
    var script = document.createElement('script');
    script.type = 'text/javascript';
    script.src = src;
    script.onload = callback;
    document.head.appendChild(script);
}

function loadStylesheet(href) {
    var link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = href;
    document.head.appendChild(link);
}

loadStylesheet('https://unpkg.com/leaflet@1.7.1/dist/leaflet.css');
loadStylesheet('https://cdnjs.cloudflare.com/ajax/libs/leaflet.draw/1.0.4/leaflet.draw.css');

loadScript('https://unpkg.com/leaflet@1.7.1/dist/leaflet.js', function() {
    loadScript('https://cdnjs.cloudflare.com/ajax/libs/leaflet.draw/1.0.4/leaflet.draw.js', function() {

        const isParcelRiskPage = !!document.querySelector('script[src*="parcel_risk_analysis.js"]');

        const defaultCenter = isParcelRiskPage ? [39.93, 32.85] : [39.93, 32.85];
        const defaultZoom = isParcelRiskPage ? 10 : 10;

        var map = L.map('map').setView(defaultCenter, defaultZoom);

        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 18,
        }).addTo(map);

        window.map = map;

        var drawnItems = new L.FeatureGroup();
        map.addLayer(drawnItems);

        var drawControl = new L.Control.Draw({
            draw: {
                polygon: true,
                polyline: false,
                rectangle: true,
                circle: false,
                marker: false
            },
            edit: {
                featureGroup: drawnItems
            }
        });
        map.addControl(drawControl);

        function setArea(layer) {
            var input = document.getElementById('bbox');
            if (!layer) {
                input.value = '';
                delete input.dataset.geometry;
                return;
            }
            input.value = layer.getBounds().toBBoxString();
            input.dataset.geometry = JSON.stringify(layer.toGeoJSON().geometry);
        }

        map.on(L.Draw.Event.CREATED, function (event) {
            drawnItems.clearLayers();
            drawnItems.addLayer(event.layer);
            setArea(event.layer);
        });

        map.on(L.Draw.Event.EDITED, function (event) {
            event.layers.eachLayer(setArea);
        });

        map.on(L.Draw.Event.DELETED, function () {
            setArea(drawnItems.getLayers()[0]);
        });
    });
});
