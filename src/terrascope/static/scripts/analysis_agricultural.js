import { bindAnalysisForm, fieldValues, fillRequest, requireArea } from './analysis_form.js';
import { postJSON } from './api.js';
import { selectedArea, showLayers } from './map.js';
import { showImage, showMessage, showReport, withBusyButton } from './results.js';

const analyzeButton = document.getElementById('analyze-button');
const modeSelect = document.getElementById('mode');
const satelliteImage = document.getElementById('satellite-image');
const imageStatus = document.getElementById('image-placeholder');
const areaSize = document.getElementById('area-size');
const analysisResults = document.getElementById('analysis-results');

/** Request the advanced analysis and show its report and maps. */
function analyze(button, request) {
    return withBusyButton(button, 'Analiz Ediliyor...', async () => {
        showMessage(analysisResults, 'Gelişmiş analiz yürütülüyor, lütfen bekleyiniz...', { busy: true });
        try {
            const data = await request();
            if (data.request) {
                fillRequest(data.request);
            }
            showReport(analysisResults, data.report_html);
            showLayers(selectedArea().bbox, data.layers);
        } catch (error) {
            console.error(error);
            showMessage(analysisResults, `Hata: ${error.message}`, { error: true });
        }
    });
}

const parameters = () => fieldValues('start_date', 'end_date', 'mode');

bindAnalysisForm(document.getElementById('image-form'), {
    url: '/get_satellite_image',
    status: imageStatus,
    progress: 'Uydu görüntüsü alınıyor, lütfen bekleyiniz...',
    parameters,
    onSample: ({ currentTarget }) => {
        analyze(currentTarget, () => postJSON('/agricultural_analysis/sample', {}));
    },
    onStart: () => {
        satelliteImage.style.display = 'none';
        imageStatus.style.display = 'block';
    },
    onError: () => {
        areaSize.textContent = 'Görüntü alınamadı.';
    },
    onResult: ({ image, legend, area_size }, area) => {
        showImage('satellite-image', image);
        satelliteImage.style.display = 'block';
        showLayers(area.bbox, [{ title: modeSelect.selectedOptions[0].text, image, legend }]);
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
    analyze(analyzeButton, () => postJSON('/agricultural_analysis', { ...area, ...parameters() }));
});
