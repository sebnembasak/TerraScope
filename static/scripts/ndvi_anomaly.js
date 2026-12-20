document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('analysis-form');
    const methodSelect = document.getElementById('method');
    const contaminationInput = document.getElementById('contamination');

    // Hata veren 'contamination-label' yerine 'contamination-group' kullanıldı
    const contaminationGroup = document.getElementById('contamination-group');

    // Isolation Forest seçiliyken contamination alanını göster/gizle
    const toggleContamination = () => {
        // Form grubunun tamamını gizle/göster (daha güvenilir)
        contaminationGroup.style.display = methodSelect.value === 'isoforest' ? 'flex' : 'none';
    };

    methodSelect.addEventListener('change', toggleContamination);
    toggleContamination(); // Sayfa yüklenince kontrol et

    form.addEventListener('submit', async function (e) {
        // BU SATIR, sayfa yenilenmesini engelleyen kritik satırdır.
        e.preventDefault();

        const bboxVal = document.getElementById('bbox').value;
        if (!bboxVal) {
            alert('Lütfen analiz için bir alan seçin!');
            return;
        }

        const payload = {
            bbox: bboxVal.split(',').map(Number),
            start_date_1: document.getElementById('start_date_1').value,
            end_date_1: document.getElementById('end_date_1').value,
            start_date_2: document.getElementById('start_date_2').value,
            end_date_2: document.getElementById('end_date_2').value,
            method: methodSelect.value,
            // Contamination değeri
            contamination: parseFloat(contaminationInput.value)
        };

        try {
            // Analiz sonuçları için bekleme mesajı göster
            document.getElementById('commentary').innerHTML = '<p>Analiz yürütülüyor, lütfen bekleyiniz...</p>';

            const response = await fetch('/ndvi_anomaly', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            // Sadece JSON data'nın doğru geldiği koşulunu kontrol ediyoruz.
            if (response.ok && data.difference_heatmap && data.anomaly_heatmap && data.stats && data.diff_histogram) {
                // Haritaları ve Histogramı göster
                document.getElementById('diff-heatmap').src = 'data:image/png;base64,' + data.difference_heatmap;
                document.getElementById('anomaly-heatmap').src = 'data:image/png;base64,' + data.anomaly_heatmap;
                document.getElementById('diff-histogram').src = 'data:image/png;base64,' + data.diff_histogram;

                // İstatistikleri göster (Daha detaylı hale getirildi)
                document.getElementById('stats').innerHTML = `
                    <h3>📊 Nicel İstatistikler</h3>
                    <table>
                        <tr><td>Genel Ortalama Fark:</td><td>${data.stats.mean_difference}</td></tr>
                        <tr><td>Standart Sapma:</td><td>${data.stats.std_difference}</td></tr>
                        <tr><td>Kritik Anomali Oranı:</td><td><strong style="color: darkred;">%${data.stats.anomaly_ratio_percent}</strong></td></tr>
                        <tr><td>İyileşme Alan Oranı:</td><td><span style="color: green;">%${data.stats.positive_change_percent}</span> (Ort. Artış: +${data.stats.mean_positive_change})</td></tr>
                        <tr><td>Kötüleşme Alan Oranı:</td><td><span style="color: red;">%${data.stats.negative_change_percent}</span> (Ort. Düşüş: ${data.stats.mean_negative_change})</td></tr>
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