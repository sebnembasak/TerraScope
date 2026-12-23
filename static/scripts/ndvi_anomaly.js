import { bindIndexForm, fieldValues } from './analysis_form.js';
import { showCommentary, showImage, showStats } from './results.js';

const method = document.getElementById('method');
const contaminationGroup = document.getElementById('contamination-group');

function toggleContamination() {
    contaminationGroup.style.display = method.value === 'isoforest' ? 'flex' : 'none';
}

method.addEventListener('change', toggleContamination);
toggleContamination();

bindIndexForm({
    url: '/ndvi_anomaly',
    progress: 'Analiz yürütülüyor, lütfen bekleyiniz...',
    parameters: () => fieldValues(
        'start_date_1', 'end_date_1', 'start_date_2', 'end_date_2', 'method', 'contamination',
    ),
    onResult: ({ stats, commentary, difference_heatmap, anomaly_heatmap, diff_histogram }) => {
        showImage('diff-heatmap', difference_heatmap);
        showImage('anomaly-heatmap', anomaly_heatmap);
        showImage('diff-histogram', diff_histogram);
        showStats('📊 Nicel İstatistikler', [
            ['Genel Ortalama Fark:', stats.mean_difference],
            ['Standart Sapma:', stats.std_difference],
            ['Belirgin Düşüş Oranı:', `%${stats.anomaly_ratio_percent}`, 'var(--danger-color)'],
            [
                'İyileşme Alan Oranı:',
                `%${stats.positive_change_percent} (Ort. Artış: +${stats.mean_positive_change})`,
            ],
            [
                'Kötüleşme Alan Oranı:',
                `%${stats.negative_change_percent} (Ort. Düşüş: ${stats.mean_negative_change})`,
            ],
        ]);
        showCommentary(commentary);
    },
});
