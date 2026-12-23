import { bindReportForm, fieldValues } from './analysis_form.js';

bindReportForm(document.getElementById('green-sentinel-form'), {
    url: '/green_city_analysis',
    container: document.getElementById('green-city-analysis-results'),
    progress: 'Analiz yürütülüyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('mode', 'start_date', 'end_date'),
});
