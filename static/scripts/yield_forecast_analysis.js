import { bindIndexForm, fieldValues } from './analysis_form.js';
import { clearResults, showCommentary, showImage, showStats } from './results.js';

const heatmap = document.getElementById('yield-gap-heatmap');
const placeholder = document.getElementById('map-placeholder');

function hideHeatmap(message) {
    heatmap.style.display = 'none';
    placeholder.style.display = 'block';
    placeholder.textContent = message;
}

bindIndexForm({
    url: '/yield_forecast_analysis',
    progress: 'Verim açığı tahmini yürütülüyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('current_date', 'historical_start_date', 'historical_end_date'),
    onStart: () => {
        clearResults();
        hideHeatmap('Veriler işleniyor...');
    },
    onError: () => hideHeatmap('Harita oluşturulamadı.'),
    onResult: ({ mean_yield_gap_percent, gap_label, commentary, yield_gap_heatmap }) => {
        showImage('yield-gap-heatmap', yield_gap_heatmap);
        heatmap.style.display = 'block';
        placeholder.style.display = 'none';
        showStats('📊 Nicel Tahminler', [
            ['Tahmini Ortalama Verim Açığı:', `%${mean_yield_gap_percent}`],
            ['Durum:', gap_label],
        ]);
        showCommentary(commentary);
    },
});
