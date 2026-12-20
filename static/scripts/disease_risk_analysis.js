// scripts/disease_risk_analysis.js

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
        };

        try {
            // Yükleniyor ikonu eklendi
            document.getElementById('commentary').innerHTML = '<p><i class="fas fa-sync fa-spin"></i> Makine öğrenmesi sınıflandırması yürütülüyor, lütfen bekleyiniz...</p>';

            const response = await fetch('/disease_risk', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (response.ok && data.risk_heatmap && data.prob_heatmap && data.stats) {
                // Haritaları göster
                document.getElementById('risk-heatmap').src = 'data:image/png;base64,' + data.risk_heatmap;
                document.getElementById('prob-heatmap').src = 'data:image/png;base64,' + data.prob_heatmap;

                // İstatistikleri göster
                document.getElementById('stats').innerHTML = `
                    <h3>📊 Sınıflandırma İstatistikleri</h3>
                    <table>
                        <tr><td>Yüksek Riskli Piksel Sayısı:</td><td>${data.stats.risky_pixels_count}</td></tr>
                        <tr><td>Toplam Analiz Edilen Piksel:</td><td>${data.stats.total_valid_pixels}</td></tr>
                        <tr><td>Yüksek Riskli Alan Oranı:</td><td><strong style="color: var(--danger-color);">%${data.stats.risky_area_percent}</strong></td></tr>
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