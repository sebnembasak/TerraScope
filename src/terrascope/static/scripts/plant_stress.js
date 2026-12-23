import { bindIndexForm, fieldValues } from './analysis_form.js';
import { showCommentary, showImage, showStats } from './results.js';

bindIndexForm({
    url: '/plant_stress',
    progress: 'Bitkiler tarlanın en iyi durumdaki yerleriyle karşılaştırılıyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('start_date', 'end_date'),
    onResult: ({ stats, charts, commentary }) => {
        showImage('stress-map', charts.stress_map);
        showImage('chlorophyll-map', charts.chlorophyll_map);
        showImage('water-map', charts.water_map);
        showStats('📊 Karşılaştırma İstatistikleri', [
            ['Geride Kalan Alan:', `%${stats.below_reference_percent}`, 'var(--danger-color)'],
            ['Düşük Klorofil:', `%${stats.low_chlorophyll_percent}`],
            ['Düşük Su:', `%${stats.low_water_percent}`],
            ['Değerlendirilen Piksel:', stats.assessed_pixels],
        ]);
        showCommentary(commentary);
    },
});
