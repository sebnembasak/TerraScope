import { postJSON } from './api.js';
import { clearDownloads, offerDownloads } from './downloads.js';
import { clearLayers, drawArea, selectedArea, showLayers } from './map.js';
import {
    clearResults, showMessage, showReport, showStats, showText, withBusyButton,
} from './results.js';

/** Read form fields by element id, keyed by the same names. */
export function fieldValues(...ids) {
    return Object.fromEntries(ids.map(id => [id, document.getElementById(id).value]));
}

/** Return the drawn area, or ask for one in the status element and return null. */
export function requireArea(status) {
    const area = selectedArea();
    if (!area) {
        showMessage(status, 'Önce haritada bir alan çizin. Çizim araçları haritanın solundadır.', { error: true });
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
 * Bind the two ways to run the analysis of the page: submitting the form sends the drawn area with
 * the form's parameters, and the example button requests the ready-made example. The returned map
 * layers are shown on the map and its files are offered for download.
 *
 * @param {object} options
 * @param {string} options.url Analysis endpoint.
 * @param {string} options.progress Text shown while the analysis runs.
 * @param {() => object} options.parameters Request fields other than the area.
 * @param {(data: object) => void} options.onResult Renders a successful response.
 */
export function bindAnalysisForm({ url, progress, parameters, onResult }) {
    const form = document.getElementById('analysis-form');
    const status = document.getElementById('commentary');
    const sampleButton = form.querySelector('.sample-button');

    const run = (button, task) => withBusyButton(button, 'Çalışıyor...', async () => {
        clearLayers();
        clearDownloads();
        clearResults();
        showMessage(status, progress, { busy: true });
        try {
            await task();
        } catch (error) {
            console.error(error);
            showMessage(status, error.message, { error: true });
        }
    });
    const show = (data, address, request) => {
        onResult(data);
        showLayers(request.bbox, data.layers);
        offerDownloads(status, { url: address, request, stats: data.stats });
    };

    form.addEventListener('submit', event => {
        event.preventDefault();
        const area = requireArea(status);
        if (!area) {
            return;
        }
        run(form.querySelector('button[type="submit"]'), async () => {
            const request = { ...area, ...parameters() };
            show(await postJSON(url, request), url, request);
        });
    });

    sampleButton.addEventListener('click', () => run(sampleButton, async () => {
        const address = `${url}/sample`;
        const data = await postJSON(address, {});
        fillRequest(data.request);
        show(data, address, { ...data.request, ...selectedArea() });
    }));
}

/**
 * Bind a page whose endpoint returns a server-rendered report.
 *
 * `summarise` turns the statistics into `{ rows, text }` for the panel beside the map.
 */
export function bindReportForm({ summarise, onResult, ...options }) {
    bindAnalysisForm({
        ...options,
        onResult: data => {
            const { rows, text } = summarise(data.stats);
            showStats(rows);
            showText(text);
            showReport(data.report_html);
            onResult?.(data);
        },
    });
}
