import { bindReportForm, fieldValues } from './analysis_form.js';

const reportArea = document.getElementById('report-area');

bindReportForm(document.getElementById('analysis-form'), {
    url: '/parcel_risk',
    container: reportArea,
    progress: 'Uydu verileri alınıyor ve parsel değerlendiriliyor, lütfen bekleyiniz...',
    parameters: () => fieldValues('crop_type', 'end_date'),
    onResult: () => reportArea.scrollIntoView({ behavior: 'smooth' }),
});
