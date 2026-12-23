import { postJSON } from './api.js';
import { selectedArea } from './map.js';
import { clearResults, showMessage, showReport, withBusyButton } from './results.js';

/** Read form fields by element id, keyed by the same names. */
export function fieldValues(...ids) {
    return Object.fromEntries(ids.map(id => [id, document.getElementById(id).value]));
}

/** Return the drawn area, or ask the user to draw one and return null. */
export function requireArea() {
    const area = selectedArea();
    if (!area) {
        alert('Lütfen analiz için haritada bir alan seçin!');
    }
    return area;
}

/**
 * Send the drawn area with the form's parameters whenever the form is submitted.
 *
 * @param {HTMLFormElement} form
 * @param {object} options
 * @param {string} options.url Analysis endpoint.
 * @param {HTMLElement} options.status Container for the progress and error messages.
 * @param {string} options.progress Text shown while the analysis runs.
 * @param {() => object} options.parameters Request fields other than the area.
 * @param {(data: object) => void} options.onResult Renders a successful response.
 * @param {() => void} [options.onStart] Clears the output of an earlier analysis.
 * @param {() => void} [options.onError] Runs after the error message is shown.
 */
export function bindAnalysisForm(form, options) {
    form.addEventListener('submit', event => {
        event.preventDefault();
        const area = requireArea();
        if (!area) {
            return;
        }
        const button = form.querySelector('button[type="submit"]');
        withBusyButton(button, 'Analiz Ediliyor...', async () => {
            options.onStart?.();
            showMessage(options.status, options.progress, { busy: true });
            try {
                options.onResult(await postJSON(options.url, { ...area, ...options.parameters() }));
            } catch (error) {
                console.error(error);
                showMessage(options.status, `Hata: ${error.message}`, { error: true });
                options.onError?.();
            }
        });
    });
}

/** Bind a form whose endpoint returns a server-rendered report. */
export function bindReportForm(form, { container, onResult, ...options }) {
    bindAnalysisForm(form, {
        ...options,
        status: container,
        onResult: data => {
            showReport(container, data.report_html);
            onResult?.(data);
        },
    });
}

/** Bind the form of a page with commentary, statistics and index maps. */
export function bindIndexForm(options) {
    bindAnalysisForm(document.getElementById('analysis-form'), {
        status: document.getElementById('commentary'),
        onStart: clearResults,
        ...options,
    });
}
