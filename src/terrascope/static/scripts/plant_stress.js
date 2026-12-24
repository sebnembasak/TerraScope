import { bindAnalysisForm, fieldValues } from './analysis_form.js';
import { fixed, showCommentary, showImage, showStats } from './results.js';

bindAnalysisForm({
    url: '/plant_stress',
    progress: 'Bitkiler tarlanın en iyi durumdaki yerleriyle karşılaştırılıyor.',
    parameters: () => fieldValues('start_date', 'end_date'),
    onResult: ({ stats, charts, commentary }) => {
        showImage('stress-map', charts.stress_map);
        showImage('chlorophyll-map', charts.chlorophyll_map);
        showImage('water-map', charts.water_map);
        showStats([
            ['Geride kalan alan', `%${fixed(stats.below_reference_percent, 1)}`],
            ['Düşük klorofil', `%${fixed(stats.low_chlorophyll_percent, 1)}`],
            ['Düşük su', `%${fixed(stats.low_water_percent, 1)}`],
            ['Değerlendirilen piksel', stats.assessed_pixels],
        ]);
        showCommentary(commentary);
    },
});
