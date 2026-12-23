import { bindIndexForm, fieldValues } from './analysis_form.js';
import { showCommentary, showImage, showStats } from './results.js';

bindIndexForm({
    url: '/disease_risk',
    progress: 'Makine öğrenmesi sınıflandırması yürütülüyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('start_date', 'end_date'),
    onResult: ({ stats, commentary, risk_heatmap, prob_heatmap }) => {
        showImage('risk-heatmap', risk_heatmap);
        showImage('prob-heatmap', prob_heatmap);
        showStats('📊 Sınıflandırma İstatistikleri', [
            ['Yüksek Riskli Piksel Sayısı:', stats.risky_pixels_count],
            ['Toplam Analiz Edilen Piksel:', stats.total_valid_pixels],
            ['Yüksek Riskli Alan Oranı:', `%${stats.risky_area_percent}`, 'var(--danger-color)'],
        ]);
        showCommentary(commentary);
    },
});
