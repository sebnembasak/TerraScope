// scripts/fire_analysis.js

document.addEventListener('DOMContentLoaded', function() {
    const form = document.getElementById('fire-analysis-form');
    const resultsDiv = document.getElementById('fire-analysis-results');
    const submitButton = form.querySelector('button[type="submit"]');

    form.addEventListener('submit', async function(event) {
        event.preventDefault();

        const bboxValue = document.getElementById('bbox').value;
        if (!bboxValue) {
            alert('Lütfen analiz için haritada bir alan seçin!');
            return;
        }

        const bbox = bboxValue.split(',').map(Number);
        const fire_date = document.getElementById('fire_date').value;

        // Yükleniyor durumu
        resultsDiv.innerHTML = '<p class="empty-state"><i class="fas fa-sync fa-spin"></i> Yangın hasarı analizi yürütülüyor, lütfen bekleyiniz...</p>';
        submitButton.disabled = true;
        submitButton.innerHTML = '<i class="fas fa-sync fa-spin"></i> Analiz Ediliyor...';

        try {
            const response = await fetch('/fire_analysis', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ bbox, fire_date })
            });

            if (!response.ok) {
                // API'dan gelen hata mesajını yakalamaya çalış
                const errorData = await response.json().catch(() => ({}));
                const errorMessage = errorData.error || `HTTP error! status: ${response.status}`;
                throw new Error(errorMessage);
            }

            const data = await response.json();

            // Sunucudan gelen HTML'i sonuç alanına yerleştir
            resultsDiv.innerHTML = data.fire_analysis_results || '<p class="empty-state">Analiz sonucu alınamadı.</p>';

        } catch (error) {
            console.error('Error:', error);
            resultsDiv.innerHTML = `<p style="color: var(--danger-color); font-weight: bold;"><i class="fas fa-exclamation-triangle"></i> Hata oluştu: ${error.message}</p>`;
        } finally {
            // Butonu sıfırla
            submitButton.disabled = false;
            submitButton.innerHTML = '<i class="fas fa-chart-pie"></i> Yangın Hasarını Analiz Et';
        }
    });
});