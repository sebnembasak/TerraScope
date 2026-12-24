import { bindAnalysisForm, fieldValues, fillRequest, requireArea } from './analysis_form.js';
import { postJSON } from './api.js';
import { clearDownloads, offerDownloads } from './downloads.js';
import { selectedArea, showLayers } from './map.js';
import { showImage, showMessage, showReport, withBusyButton } from './results.js';

const analyzeButton = document.getElementById('analyze-button');
const modeSelect = document.getElementById('mode');
const satelliteImage = document.getElementById('satellite-image');
const imageStatus = document.getElementById('image-placeholder');
const areaSize = document.getElementById('area-size');
const analysisResults = document.getElementById('analysis-results');

const ANALYSIS_URL = '/agricultural_analysis';

/** Run the analysis, or its ready-made example, and show its report and maps. */
function analyze(button, url, parameters) {
    return withBusyButton(button, 'Analiz Ediliyor...', async () => {
        clearDownloads();
        showMessage(analysisResults, 'Analiz yürütülüyor, lütfen bekleyiniz...', { busy: true });
        try {
            const data = await postJSON(url, parameters);
            if (data.request) {
                fillRequest(data.request);
            }
            showReport(analysisResults, data.report_html);
            const request = { ...parameters, ...data.request, ...selectedArea() };
            showLayers(request.bbox, data.layers);
            offerDownloads(analysisResults, { url, request, stats: data.stats });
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
        analyze(currentTarget, `${ANALYSIS_URL}/sample`, {});
    },
    onStart: () => {
        satelliteImage.style.display = 'none';
        imageStatus.style.display = 'block';
    },
    onError: () => {
        areaSize.textContent = 'Görüntü alınamadı.';
    },
    onResult: ({ image, legend, area_size }, { bbox }) => {
        showImage('satellite-image', image);
        satelliteImage.style.display = 'block';
        showLayers(bbox, [{ title: modeSelect.selectedOptions[0].text, image, legend }]);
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
    analyze(analyzeButton, ANALYSIS_URL, { ...area, ...parameters() });
});
