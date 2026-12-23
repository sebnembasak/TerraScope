import { bindReportForm, fieldValues } from './analysis_form.js';

bindReportForm(document.getElementById('fire-analysis-form'), {
    url: '/fire_analysis',
    container: document.getElementById('fire-analysis-results'),
    progress: 'Yangın hasarı analizi yürütülüyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('fire_date'),
});
