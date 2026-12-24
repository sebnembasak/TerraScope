import { postForFile } from './api.js';
import { withBusyButton } from './results.js';

let bar = null;

function save(blob, name) {
    const link = Object.assign(document.createElement('a'), {
        href: URL.createObjectURL(blob),
        download: name,
    });
    link.click();
    // Some browsers read the address only after the click has been handled.
    setTimeout(() => URL.revokeObjectURL(link.href), 10_000);
}

function downloadButton(icon, label, task) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'secondary-action';
    const symbol = document.createElement('i');
    symbol.className = `fas ${icon}`;
    button.append(symbol, ` ${label}`);
    button.addEventListener('click', async () => {
        bar.querySelector('.form-error')?.remove();
        try {
            await withBusyButton(button, 'Hazırlanıyor...', task);
        } catch (error) {
            console.error(error);
            const message = document.createElement('p');
            message.className = 'form-error';
            message.setAttribute('role', 'alert');
            message.textContent = `Hata: ${error.message}`;
            bar.append(message);
        }
    });
    return button;
}

/** Describe the analysed area as GeoJSON, with the request and the numeric results. */
function areaFeature(name, { geometry, bbox, ...parameters }, stats) {
    const simple = Object.entries({ ...parameters, ...stats })
        .filter(([, value]) => value !== null && typeof value !== 'object');
    return { type: 'Feature', geometry, properties: { analysis: name, ...Object.fromEntries(simple) } };
}

/** Remove the downloads of an earlier analysis. */
export function clearDownloads() {
    bar?.remove();
    bar = null;
}

/**
 * Show the download buttons of a finished analysis above its result.
 *
 * @param {HTMLElement} result Element that shows the result.
 * @param {object} analysis
 * @param {string} analysis.url Endpoint that answered. Its files are served below the same address.
 * @param {object} analysis.request Request fields with the area as `geometry`.
 * @param {object} analysis.stats Statistics from the response.
 */
export function offerDownloads(result, { url, request, stats }) {
    clearDownloads();
    const name = url.split('/')[1];
    bar = document.createElement('div');
    bar.className = 'download-bar';
    bar.append(
        downloadButton('fa-file-pdf', 'PDF rapor', async () => {
            save(await postForFile(`${url}/pdf`, request), `terrascope_${name}.pdf`);
        }),
        downloadButton('fa-map', 'Haritalar (GeoTIFF)', async () => {
            save(await postForFile(`${url}/geotiff`, request), `terrascope_${name}.zip`);
        }),
        downloadButton('fa-draw-polygon', 'Alan sınırı (GeoJSON)', () => {
            const content = JSON.stringify(areaFeature(name, request, stats), null, 2);
            save(new Blob([content], { type: 'application/geo+json' }), `terrascope_${name}.geojson`);
        }),
    );
    result.before(bar);
}
