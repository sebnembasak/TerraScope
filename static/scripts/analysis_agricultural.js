// scripts/analysis_agricultural.js

document.addEventListener('DOMContentLoaded', function () {
    const form = document.getElementById('image-form');
    const analyzeButton = document.getElementById('analyze-button');
    const satelliteImage = document.getElementById('satellite-image');
    const imagePlaceholder = document.getElementById('image-placeholder');
    const analysisResults = document.getElementById('analysis-results');
    const areaSizeDisplay = document.getElementById('area-size');
    const getImageButton = document.querySelector('.btn-full-width');


    // Görüntü Al formu
    form.addEventListener('submit', async function (event) {
        event.preventDefault();

        const bbox = document.getElementById('bbox').value;
        if (!bbox) {
            alert('Lütfen haritada bir analiz alanı seçin!');
            return;
        }

        const bboxArray = bbox.split(',').map(Number);
        const mode = document.getElementById('mode').value;
        const start_date = document.getElementById('start_date').value;
        const end_date = document.getElementById('end_date').value;

        // Yükleniyor durumu göster
        imagePlaceholder.innerText = 'Uydu görüntüsü alınıyor, lütfen bekleyiniz...';
        imagePlaceholder.style.color = 'var(--info-color)';
        satelliteImage.style.display = 'none';
        getImageButton.disabled = true;
        getImageButton.innerHTML = '<i class="fas fa-sync fa-spin"></i> Görüntü Alınıyor...';

        try {
            const response = await fetch('/get_satellite_image', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ bbox: bboxArray, start_date, end_date, mode})
            });

            const data = await response.json();

            if (data && data.image && data.area_size !== undefined) {
                // Başarılı yüklenme
                satelliteImage.src = 'data:image/png;base64,' + data.image;
                satelliteImage.style.display = 'block';
                imagePlaceholder.style.display = 'none';
                imagePlaceholder.style.color = 'var(--secondary-color)'; // Rengi normale döndür

                areaSizeDisplay.innerHTML = `Alan Büyüklüğü: <strong>${data.area_size} km²</strong>`;

                analysisResults.innerHTML = '<p class="empty-state">Analiz sonuçlarını görmek için yukarıdaki butona tıklayın.</p>';


            } else if (data && data.error) {
                // Hata durumu
                satelliteImage.style.display = 'none';
                imagePlaceholder.style.display = 'block';
                imagePlaceholder.innerText = `Hata: ${data.error}`;
                imagePlaceholder.style.color = 'var(--danger-color)';
                areaSizeDisplay.innerText = 'Görüntü alınamadı.';
                console.error('Yanıt verisi hatası:', data);
            }

        } catch (error) {
            // Genel network hatası
            satelliteImage.style.display = 'none';
            imagePlaceholder.style.display = 'block';
            imagePlaceholder.innerText = 'Görüntü alınırken bir ağ hatası oluştu.';
            imagePlaceholder.style.color = 'var(--danger-color)';
            console.error('Hata:', error);

        } finally {
            // Butonu sıfırla
            getImageButton.disabled = false;
            getImageButton.innerHTML = '<i class="fas fa-download"></i> Görüntü Verisini Al ve Haritada Göster';
        }
    });

    // Gelişmiş Analiz butonu
    analyzeButton.addEventListener('click', async function () {
        const bbox = document.getElementById('bbox').value;
        if (!bbox) {
            alert('Lütfen haritada bir analiz alanı seçin!');
            return;
        }
        if (satelliteImage.style.display === 'none') {
            alert('Lütfen önce uydu görüntüsünü alın.');
            return;
        }

        const bboxArray = bbox.split(',').map(Number);
        const start_date = document.getElementById('start_date').value;
        const end_date = document.getElementById('end_date').value;
        const mode = document.getElementById('mode').value;

        // Analiz yükleniyor durumu
        analysisResults.innerHTML = '<p class="empty-state"><i class="fas fa-sync fa-spin"></i> Gelişmiş analiz yürütülüyor, lütfen bekleyiniz...</p>';
        analyzeButton.disabled = true;
        analyzeButton.innerHTML = '<i class="fas fa-sync fa-spin"></i> Analiz Ediliyor...';

        try {
            const response = await fetch('/agricultural_analysis', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ bbox: bboxArray, start_date, end_date, mode })
            });

            const data = await response.json().catch(() => ({}));
            if (!response.ok) {
                throw new Error(data.error || `Sunucu hatası (${response.status})`);
            }

            analysisResults.innerHTML = data.analysis_html || '<p class="empty-state">Gelen analiz verisi uygun değil.</p>';

        } catch (error) {
            console.error('Hata:', error);
            analysisResults.innerHTML = `<p class="empty-state" style="color: var(--danger-color);">Bir hata oluştu: ${error.message}</p>`;
        } finally {
            // Butonu sıfırla
            analyzeButton.disabled = false;
            analyzeButton.innerHTML = '<i class="fas fa-chart-area"></i> Gelişmiş Analiz Yap (Seçili Görüntü Üzerinde)';
        }
    });
});