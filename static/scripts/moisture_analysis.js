document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('analysis-form');

    form.addEventListener('submit', async function (e) {
        e.preventDefault();

        const bboxVal = document.getElementById('bbox').value;
        if (!bboxVal) {
            alert('Lütfen analiz için bir alan seçin!');
            return;
        }

        const payload = {
            bbox: bboxVal.split(',').map(Number),
            geometry: drawnGeometry(),
            start_date: document.getElementById('start_date').value,
            end_date: document.getElementById('end_date').value,
            contamination: parseFloat(document.getElementById('contamination').value)
        };

        try {
            document.getElementById('commentary').innerHTML = '<p><i class="fas fa-sync fa-spin"></i> Su stresi analizi yürütülüyor, lütfen bekleyiniz...</p>';

            const response = await fetch('/moisture_analysis', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (response.ok && data.ndmi_heatmap && data.anomaly_heatmap && data.stats) {
                document.getElementById('ndmi-heatmap').src = 'data:image/png;base64,' + data.ndmi_heatmap;
                document.getElementById('anomaly-heatmap').src = 'data:image/png;base64,' + data.anomaly_heatmap;

                document.getElementById('stats').innerHTML = `
                    <h3>📊 Nicel İstatistikler</h3>
                    <table>
                        <tr><td>Ortalama NDMI:</td><td><strong style="font-size: 1.1em; color: var(--info-color);">${data.stats.mean_ndmi}</strong></td></tr>
                        <tr><td>Standart Sapma:</td><td>${data.stats.std_ndmi}</td></tr>
                        <tr><td>Düşük Nem Göstergeli Alan:</td><td><strong style="color: var(--danger-color);">%${data.stats.dry_area_percent}</strong></td></tr>
                        <tr><td>Yüksek Nem Göstergeli Alan:</td><td>%${data.stats.wet_area_percent}</td></tr>
                        <tr><td>Bitkili Alan Oranı:</td><td>%${data.stats.vegetated_percent}</td></tr>
                    </table>
                `;

                document.getElementById('commentary').innerHTML = data.commentary.replace(/\n/g, '<br>');

            } else if (data.error) {
                showAnalysisError(`Hata: ${data.error}`);
            } else {
                showAnalysisError('Yanıt uygun biçimde gelmedi.');
            }
        } catch (error) {
            showAnalysisError(`Bir hata oluştu: ${error.message}`);
        }
    });
});