document.getElementById('green-sentinel-form').addEventListener('submit', async (event) => {
    event.preventDefault();

    const results = document.getElementById('green-city-analysis-results');
    const bboxValue = document.getElementById('bbox').value;
    if (!bboxValue) {
        alert('Lütfen analiz için haritada bir alan seçin!');
        return;
    }

    const payload = {
        bbox: bboxValue.split(',').map(Number),
        geometry: drawnGeometry(),
        mode: document.getElementById('mode').value,
        start_date: document.getElementById('start_date').value,
        end_date: document.getElementById('end_date').value,
    };

    results.textContent = 'Analiz yürütülüyor, lütfen bekleyiniz...';

    try {
        const response = await fetch('/green_city_analysis', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload),
        });
        const data = await response.json().catch(() => ({}));

        if (!response.ok) {
            throw new Error(data.error || `Sunucu hatası (${response.status})`);
        }
        results.innerHTML = data.analysis_html;
    } catch (error) {
        results.textContent = `Hata: ${error.message}`;
    }
});
