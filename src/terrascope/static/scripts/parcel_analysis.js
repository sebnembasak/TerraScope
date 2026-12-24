import { bindReportForm, fieldValues } from './analysis_form.js';
import { fixed } from './results.js';

// Matches the first year the server accepts.
const FIRST_COMPARISON_YEAR = 2017;

const endDate = document.getElementById('end_date');
const yearOptions = document.getElementById('same_crop_years');

function selectedYears() {
    return [...yearOptions.querySelectorAll('input:checked')].map(input => Number(input.value));
}

/** Offer the years before the analysis date and keep the given ones selected. */
function showYearOptions(selected) {
    const lastYear = endDate.valueAsDate?.getUTCFullYear() ?? 0;
    const options = [];
    for (let year = FIRST_COMPARISON_YEAR; year < lastYear; year += 1) {
        const input = document.createElement('input');
        input.type = 'checkbox';
        input.value = year;
        input.checked = selected.includes(year);
        const label = document.createElement('label');
        label.append(input, String(year));
        options.push(label);
    }
    yearOptions.replaceChildren(...(options.length ? options : ['Önce analiz tarihini seçin.']));
}

endDate.addEventListener('change', () => showYearOptions(selectedYears()));
showYearOptions([]);

bindReportForm({
    url: '/parcel_analysis',
    progress: 'Parselin uydu görüntüleri ölçülüyor.',
    parameters: () => ({
        ...fieldValues('crop_type', 'end_date'),
        same_crop_years: selectedYears(),
    }),
    summarise: stats => ({
        rows: [
            ['NDVI, bitki örtüsü', fixed(stats.index_means.ndvi_mean)],
            ['NDRE, klorofil göstergesi', fixed(stats.index_means.ndre_mean)],
            ['NDMI, su içeriği göstergesi', fixed(stats.index_means.ndmi_mean)],
        ],
        text: `${stats.crop}: ${stats.stage_label}\n\n${stats.stage_note}`,
    }),
    onResult: data => {
        // Only an example returns its request, and it compares no years.
        if (data.request) {
            showYearOptions([]);
        }
    },
});
