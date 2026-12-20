// scripts/yield_forecast_analysis.js

document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('analysis-form');
    // Diğer elementler
    const commentaryDiv = document.getElementById('commentary');
    const statsDiv = document.getElementById('stats');
    const heatmapImg = document.getElementById('yield-gap-heatmap');
    const mapPlaceholder = document.getElementById('map-placeholder');
    const submitButton = form.querySelector('button[type="submit"]');

    // Analiz Formu Gönderimi
    form.addEventListener('submit', async function (e) {
        e.preventDefault();

        // Hata ayıklama için konsola yazdır
        console.log('Form gönderimi yakalandı ve yenileme engellendi.');

        const bboxValue = document.getElementById('bbox').value;
        if (!bboxValue) {
            alert('Lütfen analiz için haritada bir alan seçin!');
            return;
        }

        const payload = {
            bbox: bboxValue.split(',').map(Number),
            current_date: document.getElementById('current_date').value,
            historical_start_date: document.getElementById('historical_start_date').value,
            historical_end_date: document.getElementById('historical_end_date').value,
        };

        // Yükleniyor durumu
        commentaryDiv.innerHTML = '<p><i class="fas fa-sync fa-spin"></i> Verim açığı tahmini yürütülüyor, lütfen bekleyiniz...</p>';
        statsDiv.innerHTML = '';
        heatmapImg.style.display = 'none';
        mapPlaceholder.style.display = 'block';
        mapPlaceholder.innerText = 'Veriler işleniyor...';
        submitButton.disabled = true;
        submitButton.innerHTML = '<i class="fas fa-sync fa-spin"></i> Tahmin Ediliyor...';


        try {
            const response = await fetch('/yield_forecast_analysis', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            const data = await response.json();

            if (response.ok && data.yield_gap_heatmap && data.mean_yield_gap_percent !== undefined) {
                const gapPercent = data.mean_yield_gap_percent;
                let gapClass;

                if (gapPercent >= 15) {
                    gapClass = 'high-gap';
                } else if (gapPercent >= 5) {
                    gapClass = 'high-gap';
                } else {
                    gapClass = 'low-gap';
                }

                // Haritayı göster
                heatmapImg.src = 'data:image/png;base64,' + data.yield_gap_heatmap;
                heatmapImg.style.display = 'block';
                mapPlaceholder.style.display = 'none';

                // İstatistikleri göster
                statsDiv.innerHTML = `
                    <h3>📊 Nicel Tahminler</h3>
                    <table>
                        <tr>
                            <td>Tahmini Ortalama Verim Açığı:</td>
                            <td><strong class="${gapClass}">%${gapPercent}</strong></td>
                        </tr>
                        <tr>
                            <td>Durum:</td>
                            <td><span style="font-weight: bold; color: ${gapPercent < 5 ? 'var(--success-color)' : gapPercent < 15 ? 'var(--info-color)' : 'var(--danger-color)'}">
                                ${gapPercent < 5 ? 'Mükemmel/Düşük Açık' : gapPercent < 15 ? 'Hafif/Orta Açık' : 'Yüksek Açık/Kritik Risk'}
                            </span></td>
                        </tr>
                        <tr>
                            <td colspan="2"><small style="color: var(--secondary-color);">*Açık yüzdesi, arazinizin geçmişteki maksimum potansiyeline göre ne kadar geride olduğunu gösterir.</small></td>
                        </tr>
                    </table>
                `;

                // Yorumu göster
                commentaryDiv.innerHTML = data.commentary.replace(/\n/g, '<br>');

            } else if (data.error) {
                commentaryDiv.innerHTML = `<p style="color:var(--danger-color); font-weight:bold;">Hata: ${data.error}</p>`;
                mapPlaceholder.innerText = 'Hata nedeniyle harita yüklenemedi.';

            } else {
                commentaryDiv.innerHTML = '<p>Yanıt uygun biçimde gelmedi.</p>';
                mapPlaceholder.innerText = 'Analiz sonucu alınamadı.';
            }
        } catch (error) {
            commentaryDiv.innerHTML = `<p style="color:var(--danger-color); font-weight:bold;">Bir ağ hatası oluştu: ${error.message}</p>`;
            mapPlaceholder.innerText = 'Analiz sonucu alınamadı.';
        } finally {
            // Butonu sıfırla
            submitButton.disabled = false;
            submitButton.innerHTML = '<i class="fas fa-balance-scale"></i> Verim Açığını Hesapla ve Tahmin Et';
        }
    });
});