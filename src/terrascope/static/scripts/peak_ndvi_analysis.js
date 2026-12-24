import { bindAnalysisForm, fieldValues } from './analysis_form.js';
import { fixed, showCommentary, showImage, showStats } from './results.js';

bindAnalysisForm({
    url: '/peak_ndvi_analysis',
    progress: 'Karşılaştırma yapılıyor.',
    parameters: () => fieldValues('current_date', 'historical_start_date', 'historical_end_date'),
    onResult: ({ stats, charts, commentary }) => {
        showImage('difference-heatmap', charts.difference_heatmap);
        showStats([
            ['Zirveden ortalama fark', fixed(stats.mean_difference)],
            ['Güncel ortalama NDVI', fixed(stats.mean_current_ndvi)],
            ['Geçmiş zirve ortalaması', fixed(stats.mean_peak_ndvi)],
        ]);
        showCommentary(commentary);
    },
});
