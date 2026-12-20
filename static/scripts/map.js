// scripts/map.js

// Kütüphaneleri yükleme fonksiyonu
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

// Kütüphaneleri yükle
loadStylesheet('https://unpkg.com/leaflet@1.7.1/dist/leaflet.css');
loadStylesheet('https://cdnjs.cloudflare.com/ajax/libs/leaflet.draw/1.0.4/leaflet.draw.css');

loadScript('https://unpkg.com/leaflet@1.7.1/dist/leaflet.js', function() {
    loadScript('https://cdnjs.cloudflare.com/ajax/libs/leaflet.draw/1.0.4/leaflet.draw.js', function() {

        // --- Hangi sayfa yüklü? ---
        // Eğer parcel_risk_analysis.js yüklüyse, Portekiz merkezli başlat
        const isParcelRiskPage = !!document.querySelector('script[src*="parcel_risk_analysis.js"]');

        // Portekiz: yaklaşık 39.5°N, -8.0°E
        // Türkiye (Ankara): 39.93°N, 32.85°E
        const defaultCenter = isParcelRiskPage ? [39.93, 32.85] : [39.93, 32.85];
        const defaultZoom = isParcelRiskPage ? 10 : 10;
        //const defaultCenter = isParcelRiskPage ? [39.5, -8.0] : [39.93, 32.85];
        //const defaultZoom = isParcelRiskPage ? 7 : 10;

        var map = L.map('map').setView(defaultCenter, defaultZoom);

        L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
            maxZoom: 18,
        }).addTo(map);

        // ✅ Haritayı global hale getir
        window.map = map;

        // --- Çizim Araçları ---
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

        map.on(L.Draw.Event.CREATED, function (event) {
            var layer = event.layer;
            drawnItems.addLayer(layer);
            var bbox = layer.getBounds().toBBoxString().split(',').map(Number);
            document.getElementById('bbox').value = bbox.join(',');
        });
    });
});
