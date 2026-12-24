import { postJSON } from './api.js';
import { clearDownloads, offerDownloads } from './downloads.js';
import { clearLayers, drawArea, selectedArea, showLayers } from './map.js';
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

/** Show the area and the parameters of a ready-made example in the page. */
export function fillRequest({ geometry, ...fields }) {
    drawArea(geometry);
    for (const [id, value] of Object.entries(fields)) {
        const field = document.getElementById(id);
        field.value = value;
        field.dispatchEvent(new Event('change'));
    }
}

/**
 * Bind the two ways to run an analysis: submitting the form sends the drawn area with the form's
 * parameters, and the example button requests the ready-made example. The returned map layers are
 * shown on the map and its files are offered for download.
 *
 * @param {HTMLFormElement} form
 * @param {object} options
 * @param {string} options.url Analysis endpoint.
 * @param {HTMLElement} options.status Container for the progress and error messages.
 * @param {string} options.progress Text shown while the analysis runs.
 * @param {() => object} options.parameters Request fields other than the area.
 * @param {(data: object, request: object) => void} options.onResult Renders a successful response.
 * @param {() => void} [options.onStart] Clears the output of an earlier analysis.
 * @param {() => void} [options.onError] Runs after the error message is shown.
 * @param {() => void} [options.onSample] Replaces the default handling of the example button.
 */
export function bindAnalysisForm(form, options) {
    const run = (button, task) => withBusyButton(button, 'Analiz Ediliyor...', async () => {
        clearLayers();
        clearDownloads();
        options.onStart?.();
        showMessage(options.status, options.progress, { busy: true });
        try {
            await task();
        } catch (error) {
            console.error(error);
            showMessage(options.status, `Hata: ${error.message}`, { error: true });
            options.onError?.();
        }
    });
    const show = (data, url, request) => {
        options.onResult(data, request);
        if (data.layers) {
            showLayers(request.bbox, data.layers);
            offerDownloads(options.status, { url, request, stats: data.stats });
        }
    };

    form.addEventListener('submit', event => {
        event.preventDefault();
        const area = requireArea();
        if (!area) {
            return;
        }
        run(form.querySelector('button[type="submit"]'), async () => {
            const request = { ...area, ...options.parameters() };
            show(await postJSON(options.url, request), options.url, request);
        });
    });

    const sampleButton = form.querySelector('.sample-button');
    sampleButton.addEventListener('click', options.onSample ?? (() => {
        run(sampleButton, async () => {
            const url = `${options.url}/sample`;
            const data = await postJSON(url, {});
            fillRequest(data.request);
            show(data, url, { ...data.request, ...selectedArea() });
        });
    }));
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
