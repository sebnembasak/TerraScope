import { bindReportForm, fieldValues } from './analysis_form.js';

const reportArea = document.getElementById('report-area');

bindReportForm(document.getElementById('analysis-form'), {
    url: '/parcel_analysis',
    container: reportArea,
    progress: 'Uydu verileri alınıyor ve parsel ölçülüyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('crop_type', 'end_date'),
    onResult: () => reportArea.scrollIntoView({ behavior: 'smooth' }),
});
