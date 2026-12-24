import { bindAnalysisForm, fieldValues } from './analysis_form.js';
import { fixed, showCommentary, showImage, showStats } from './results.js';

bindAnalysisForm({
    url: '/ndre_analysis',
    progress: 'NDRE analizi yürütülüyor.',
    parameters: () => fieldValues('start_date', 'end_date'),
    onResult: ({ stats, charts, commentary }) => {
        showImage('ndre-heatmap', charts.ndre_heatmap);
        showStats([
            ['Ortalama NDRE', fixed(stats.mean_ndre)],
            ['En yüksek NDRE', fixed(stats.max_ndre)],
            ['En düşük NDRE', fixed(stats.min_ndre)],
            ['Standart sapma', fixed(stats.std_ndre)],
            ['Bitkili alan', `%${fixed(stats.vegetated_percent, 1)}`],
        ]);
        showCommentary(commentary);
    },
});
