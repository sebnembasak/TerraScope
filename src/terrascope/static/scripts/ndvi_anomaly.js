import { bindAnalysisForm, fieldValues } from './analysis_form.js';
import { fixed, showCommentary, showImage, showStats } from './results.js';

const method = document.getElementById('method');
const contaminationGroup = document.getElementById('contamination-group');

function toggleContamination() {
    contaminationGroup.style.display = method.value === 'isoforest' ? 'flex' : 'none';
}

method.addEventListener('change', toggleContamination);
toggleContamination();

bindAnalysisForm({
    url: '/ndvi_anomaly',
    progress: 'Analiz yürütülüyor.',
    parameters: () => fieldValues(
        'start_date_1', 'end_date_1', 'start_date_2', 'end_date_2', 'method', 'contamination',
    ),
    onResult: ({ stats, charts, commentary }) => {
        showImage('diff-heatmap', charts.difference_heatmap);
        showImage('anomaly-heatmap', charts.anomaly_heatmap);
        showImage('diff-histogram', charts.diff_histogram);
        showStats([
            ['Ortalama fark', fixed(stats.mean_difference)],
            ['Standart sapma', fixed(stats.std_difference)],
            ['İşaretlenen alan', `%${fixed(stats.anomaly_ratio_percent, 1)}`],
            [
                'NDVI artan alan',
                `%${fixed(stats.positive_change_percent, 1)} (ortalama +${fixed(stats.mean_positive_change)})`,
            ],
            [
                'NDVI azalan alan',
                `%${fixed(stats.negative_change_percent, 1)} (ortalama ${fixed(stats.mean_negative_change)})`,
            ],
        ]);
        showCommentary(commentary);
    },
});
