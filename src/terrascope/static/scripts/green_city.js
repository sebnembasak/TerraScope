import { bindReportForm, fieldValues } from './analysis_form.js';
import { fixed } from './results.js';

bindReportForm({
    url: '/green_city_analysis',
    progress: 'Uydu görüntüsü işleniyor.',
    parameters: () => fieldValues('mode', 'start_date', 'end_date'),
    summarise: stats => ({
        rows: [
            ...(stats.marked_percent === null
                ? [] : [['İşaretlenen alan', `%${fixed(stats.marked_percent)}`]]),
            ['Çizilen alan', `${fixed(stats.area_km2)} km²`],
        ],
        text: `${stats.description}\n\n${stats.note}`,
    }),
});
