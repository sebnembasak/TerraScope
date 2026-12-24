import { bindReportForm, fieldValues } from './analysis_form.js';
import { fixed } from './results.js';

bindReportForm({
    url: '/fire_analysis',
    progress: 'Yangın öncesi ve sonrası görüntüler karşılaştırılıyor.',
    parameters: () => fieldValues('fire_date'),
    summarise: stats => ({
        rows: [
            ['Yanmış alan', `${fixed(stats.burned_area_km2)} km²`],
            ['Yanmış alanın payı', `%${fixed(stats.burned_percent, 1)}`],
            ['Çizilen alan', `${fixed(stats.total_area_km2)} km²`],
            ['Bulutsuz bölüm', `%${fixed(stats.analysed_percent, 1)}`],
        ],
        text: 'Yanmış alan, dNBR değeri 0.1 veya üzerinde olan yerlerdir. Şiddet sınıfları USGS aralıklarıdır.'
            + ' Kesin şiddet için saha gözlemi gerekir.',
    }),
});
