import { bindIndexForm, fieldValues } from './analysis_form.js';
import { clearResults, showCommentary, showImage, showStats } from './results.js';

const heatmap = document.getElementById('difference-heatmap');
const placeholder = document.getElementById('map-placeholder');

function hideHeatmap(message) {
    heatmap.style.display = 'none';
    placeholder.style.display = 'block';
    placeholder.textContent = message;
}

bindIndexForm({
    url: '/peak_ndvi_analysis',
    progress: 'Karşılaştırma yapılıyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('current_date', 'historical_start_date', 'historical_end_date'),
    onStart: () => {
        clearResults();
        hideHeatmap('Veriler işleniyor...');
    },
    onError: () => hideHeatmap('Harita oluşturulamadı.'),
    onResult: ({ stats, charts, commentary }) => {
        showImage('difference-heatmap', charts.difference_heatmap);
        heatmap.style.display = 'block';
        placeholder.style.display = 'none';
        showStats('📊 Nicel İstatistikler', [
            ['Güncel Ortalama NDVI:', stats.mean_current_ndvi],
            ['Geçmiş Zirve Ortalaması:', stats.mean_peak_ndvi],
            ['Ortalama Fark:', stats.mean_difference, 'var(--primary-color)'],
        ]);
        showCommentary(commentary);
    },
});
