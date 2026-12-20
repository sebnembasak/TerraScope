// scripts/ndre_analysis.js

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
            document.getElementById('commentary').innerHTML = '<p><i class="fas fa-sync fa-spin"></i> NDRE analizi yürütülüyor, lütfen bekleyiniz...</p>';

            const response = await fetch('/ndre_analysis', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (response.ok && data.ndre_heatmap && data.stats) {
                // Haritayı göster
                document.getElementById('ndre-heatmap').src = 'data:image/png;base64,' + data.ndre_heatmap;

                // İstatistikleri göster
                document.getElementById('stats').innerHTML = `
                    <h3>📊 Nicel İstatistikler</h3>
                    <table>
                        <tr><td>Ortalama NDRE:</td><td><strong style="font-size: 1.1em; color: var(--info-color);">${data.stats.mean_ndre}</strong></td></tr>
                        <tr><td>Maksimum NDRE:</td><td>${data.stats.max_ndre}</td></tr>
                        <tr><td>Minimum NDRE:</td><td>${data.stats.min_ndre}</td></tr>
                        <tr><td>Standart Sapma:</td><td>${data.stats.std_ndre}</td></tr>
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