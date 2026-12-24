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
    onResult: ({ stats, charts, commentary }) => {
        showImage('diff-heatmap', charts.difference_heatmap);
        showImage('anomaly-heatmap', charts.anomaly_heatmap);
        showImage('diff-histogram', charts.diff_histogram);
        showStats('📊 Nicel İstatistikler', [
            ['Genel Ortalama Fark:', stats.mean_difference],
            ['Standart Sapma:', stats.std_difference],
            ['İşaretlenen Alan:', `%${stats.anomaly_ratio_percent}`],
            [
                'NDVI Değeri Artan Alan:',
                `%${stats.positive_change_percent} (Ort. Artış: +${stats.mean_positive_change})`,
            ],
            [
                'NDVI Değeri Azalan Alan:',
                `%${stats.negative_change_percent} (Ort. Düşüş: ${stats.mean_negative_change})`,
            ],
        ]);
        showCommentary(commentary);
    },
});
