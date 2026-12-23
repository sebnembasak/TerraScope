import { bindIndexForm, fieldValues } from './analysis_form.js';
import { showCommentary, showImage, showStats } from './results.js';

bindIndexForm({
    url: '/moisture_analysis',
    progress: 'Su stresi analizi yürütülüyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('start_date', 'end_date', 'contamination'),
    onResult: ({ stats, commentary, ndmi_heatmap, anomaly_heatmap }) => {
        showImage('ndmi-heatmap', ndmi_heatmap);
        showImage('anomaly-heatmap', anomaly_heatmap);
        showStats('📊 Nicel İstatistikler', [
            ['Ortalama NDMI:', stats.mean_ndmi, 'var(--info-color)'],
            ['Standart Sapma:', stats.std_ndmi],
            ['Düşük Nem Göstergeli Alan:', `%${stats.dry_area_percent}`, 'var(--danger-color)'],
            ['Yüksek Nem Göstergeli Alan:', `%${stats.wet_area_percent}`],
            ['Bitkili Alan Oranı:', `%${stats.vegetated_percent}`],
        ]);
        showCommentary(commentary);
    },
});
