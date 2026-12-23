import { bindIndexForm, fieldValues } from './analysis_form.js';
import { showCommentary, showImage, showStats } from './results.js';

bindIndexForm({
    url: '/ndre_analysis',
    progress: 'NDRE analizi yürütülüyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('start_date', 'end_date'),
    onResult: ({ stats, charts, commentary }) => {
        showImage('ndre-heatmap', charts.ndre_heatmap);
        showStats('📊 Nicel İstatistikler', [
            ['Ortalama NDRE:', stats.mean_ndre, 'var(--primary-color)'],
            ['Maksimum NDRE:', stats.max_ndre],
            ['Minimum NDRE:', stats.min_ndre],
            ['Standart Sapma:', stats.std_ndre],
            ['Bitkili Alan Oranı:', `%${stats.vegetated_percent}`],
        ]);
        showCommentary(commentary);
    },
});
