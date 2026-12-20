// scripts/moisture_analysis.js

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
            start_date: document.getElementById('start_date').value,
            end_date: document.getElementById('end_date').value,
            // Contamination değerini payload'a ekle
            contamination: parseFloat(document.getElementById('contamination').value)
        };

        try {
            // Yükleniyor ikonu eklendi
            document.getElementById('commentary').innerHTML = '<p><i class="fas fa-sync fa-spin"></i> Su stresi analizi yürütülüyor, lütfen bekleyiniz...</p>';

            const response = await fetch('/moisture_analysis', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (response.ok && data.ndmi_heatmap && data.anomaly_heatmap && data.stats) {
                // Haritaları göster
                document.getElementById('ndmi-heatmap').src = 'data:image/png;base64,' + data.ndmi_heatmap;
                document.getElementById('anomaly-heatmap').src = 'data:image/png;base64,' + data.anomaly_heatmap;

                // İstatistikleri göster
                document.getElementById('stats').innerHTML = `
                    <h3>📊 Nicel İstatistikler</h3>
                    <table>
                        <tr><td>Ortalama NDMI:</td><td><strong style="font-size: 1.1em; color: var(--info-color);">${data.stats.mean_ndmi}</strong></td></tr>
                        <tr><td>Standart Sapma:</td><td>${data.stats.std_ndmi}</td></tr>
                        <tr><td>Anomali Oranı:</td><td><strong style="color: var(--danger-color);">%${data.stats.anomaly_ratio_percent}</strong></td></tr>
                    </table>
                `;

                // YORUMU GÖSTER
                document.getElementById('commentary').innerHTML = data.commentary.replace(/\n/g, '<br>');

            } else if (data.error) {
                document.getElementById('analysis-results').innerHTML = `<p style="color:red;">Hata: ${data.error}</p>`;
            } else {
                document.getElementById('analysis-results').innerHTML = '<p>Yanıt uygun biçimde gelmedi.</p>';
            }
        } catch (error) {
            document.getElementById('analysis-results').innerHTML = `<p style="color:red;">Bir hata oluştu: ${error.message}</p>`;
        }
    });
});