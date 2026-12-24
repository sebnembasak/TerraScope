import { bindReportForm, fieldValues, requireArea } from './analysis_form.js';
import { postJSON } from './api.js';
import { showLayers } from './map.js';
import { fixed, showMessage, withBusyButton } from './results.js';

const imageForm = document.getElementById('image-form');
const imageStatus = document.getElementById('image-status');
const analysisForm = document.getElementById('analysis-form');

bindReportForm({
    url: '/agricultural_analysis',
    progress: 'Sezonun uydu görüntüleri ölçülüyor.',
    parameters: () => fieldValues('start_date', 'end_date'),
    summarise: stats => ({
        rows: [
            ['Ortalama NDVI', fixed(stats.ndvi.mean)],
            ['Ortalama EVI', fixed(stats.evi.mean)],
            ['Tarla içi fark (NDVI standart sapması)', fixed(stats.ndvi.stddev)],
        ],
        text: stats.findings.join('\n\n'),
    }),
    onResult: () => imageStatus.replaceChildren(),
});

imageForm.addEventListener('submit', event => {
    event.preventDefault();
    const area = requireArea(imageStatus);
    if (!area || !analysisForm.reportValidity()) {
        return;
    }
    const [option] = imageForm.elements.mode.selectedOptions;
    withBusyButton(imageForm.querySelector('button'), 'Alınıyor...', async () => {
        try {
            const { image, legend, area_size: size } = await postJSON('/get_satellite_image', {
                ...area, ...fieldValues('start_date', 'end_date', 'mode'),
            });
            showLayers(area.bbox, [{ title: option.text, image, legend }]);
            showMessage(imageStatus, `Haritada gösteriliyor. Alan ${Number(size.toPrecision(4))} km².`);
        } catch (error) {
            console.error(error);
            showMessage(imageStatus, error.message, { error: true });
        }
    });
});
