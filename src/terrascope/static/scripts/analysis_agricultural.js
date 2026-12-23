import { bindAnalysisForm, fieldValues, requireArea } from './analysis_form.js';
import { postJSON } from './api.js';
import { showImage, showMessage, showReport, withBusyButton } from './results.js';

const analyzeButton = document.getElementById('analyze-button');
const satelliteImage = document.getElementById('satellite-image');
const imageStatus = document.getElementById('image-placeholder');
const areaSize = document.getElementById('area-size');
const analysisResults = document.getElementById('analysis-results');

const parameters = () => fieldValues('start_date', 'end_date', 'mode');

bindAnalysisForm(document.getElementById('image-form'), {
    url: '/get_satellite_image',
    status: imageStatus,
    progress: 'Uydu görüntüsü alınıyor, lütfen bekleyiniz...',
    parameters,
    onStart: () => {
        satelliteImage.style.display = 'none';
        imageStatus.style.display = 'block';
    },
    onError: () => {
        areaSize.textContent = 'Görüntü alınamadı.';
    },
    onResult: ({ image, area_size }) => {
        showImage('satellite-image', image);
        satelliteImage.style.display = 'block';
        imageStatus.style.display = 'none';
        areaSize.textContent = `Alan Büyüklüğü: ${Number(area_size.toPrecision(4))} km²`;
        showMessage(analysisResults, 'Analiz sonuçlarını görmek için yukarıdaki butona tıklayın.');
    },
});

analyzeButton.addEventListener('click', () => {
    const area = requireArea();
    if (!area) {
        return;
    }
    if (satelliteImage.style.display === 'none') {
        alert('Lütfen önce uydu görüntüsünü alın.');
        return;
    }
    withBusyButton(analyzeButton, 'Analiz Ediliyor...', async () => {
        showMessage(analysisResults, 'Gelişmiş analiz yürütülüyor, lütfen bekleyiniz...', { busy: true });
        try {
            const data = await postJSON('/agricultural_analysis', { ...area, ...parameters() });
            showReport(analysisResults, data.report_html);
        } catch (error) {
            console.error(error);
            showMessage(analysisResults, `Hata: ${error.message}`, { error: true });
        }
    });
});
