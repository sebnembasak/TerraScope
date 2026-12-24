import { bindIndexForm, fieldValues } from './analysis_form.js';
import { showCommentary, showImage, showStats } from './results.js';

bindIndexForm({
    url: '/moisture_analysis',
    progress: 'NDMI analizi yürütülüyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('start_date', 'end_date', 'contamination'),
    onResult: ({ stats, charts, commentary }) => {
        showImage('ndmi-heatmap', charts.ndmi_heatmap);
        showImage('anomaly-heatmap', charts.anomaly_heatmap);
        showStats('📊 Nicel İstatistikler', [
            ['Ortalama NDMI:', stats.mean_ndmi, 'var(--primary-color)'],
            ['Standart Sapma:', stats.std_ndmi],
            ['Bitkili Alan Oranı:', `%${stats.vegetated_percent}`],
        ]);
        showCommentary(commentary);
    },
});
