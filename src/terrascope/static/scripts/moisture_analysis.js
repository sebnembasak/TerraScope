import { bindAnalysisForm, fieldValues } from './analysis_form.js';
import { fixed, showCommentary, showImage, showStats } from './results.js';

bindAnalysisForm({
    url: '/moisture_analysis',
    progress: 'NDMI analizi yürütülüyor.',
    parameters: () => fieldValues('start_date', 'end_date', 'contamination'),
    onResult: ({ stats, charts, commentary }) => {
        showImage('ndmi-heatmap', charts.ndmi_heatmap);
        showImage('anomaly-heatmap', charts.anomaly_heatmap);
        showStats([
            ['Ortalama NDMI', fixed(stats.mean_ndmi)],
            ['Standart sapma', fixed(stats.std_ndmi)],
            ['Bitkili alan', `%${fixed(stats.vegetated_percent, 1)}`],
        ]);
        showCommentary(commentary);
    },
});
