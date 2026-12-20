document.addEventListener('DOMContentLoaded', function() {
    const analysisForm = document.getElementById('analysis-form');
    const submitBtn = document.getElementById('submit-btn');
    const reportArea = document.getElementById('report-area');

    if (analysisForm) {
        analysisForm.addEventListener('submit', async function(e) {
            e.preventDefault();

            const bboxValue = document.getElementById('bbox').value;
            const cropType = document.getElementById('crop_type').value;
            const endDate = document.getElementById('end_date').value;

            if (!bboxValue) {
                alert("Lütfen haritadan bir parsel alanı çizin!");
                return;
            }

            submitBtn.disabled = true;
            submitBtn.innerHTML = '<span class="spinner-border spinner-border-sm"></span> Analiz Ediliyor...';
            reportArea.innerHTML = `
                <div class="text-center mt-5">
                    <div class="spinner-grow text-success" role="status"></div>
                    <p class="mt-2">Sentinel-2 verileri çekiliyor ve agronomik motor çalıştırılıyor...</p>
                </div>`;

            try {
                const response = await fetch('/parcel_risk', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json'
                    },
                    body: JSON.stringify({
                        bbox: bboxValue.split(',').map(Number),
                        geometry: drawnGeometry(),
                        crop_type: cropType,
                        end_date: endDate
                    })
                });

                const data = await response.json().catch(() => ({}));

                if (response.ok && data.status === 'success') {
                    reportArea.innerHTML = data.html_report;
                    reportArea.scrollIntoView({ behavior: 'smooth' });
                } else {
                    reportArea.innerHTML = `
                        <div class="alert alert-warning border-start border-4 border-warning">
                            <i class="fas fa-exclamation-triangle"></i> <strong>Hata:</strong> ${data.error || 'Analiz tamamlanamadı.'}
                        </div>`;
                }
            } catch (error) {
                console.error("Fetch Error:", error);
                reportArea.innerHTML = `
                    <div class="alert alert-danger">
                        Sunucuyla iletişim kurulamadı. Flask uygulamasının çalıştığından emin olun.
                    </div>`;
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = '<i class="fas fa-satellite"></i> Analizi Başlat ve Raporla';
            }
        });
    }
});