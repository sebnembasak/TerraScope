const PANE = 'results';

function element(tag, className, ...children) {
    const node = document.createElement(tag);
    node.className = className;
    node.append(...children);
    return node;
}

function legendContent({ colors, labels, continuous }) {
    if (continuous) {
        const bar = element('div', 'legend-bar');
        bar.style.background = `linear-gradient(to right, ${colors.join(', ')})`;
        const ends = element('div', 'legend-ends', ...labels.map(label => element('span', '', label)));
        return [bar, ends];
    }
    return labels.map((label, i) => {
        const swatch = element('span', 'color-swatch');
        swatch.style.backgroundColor = colors[i];
        return element('div', 'legend-class', swatch, label);
    });
}

/**
 * Shows the maps of an analysis on a Leaflet map, one at a time, with their legend.
 *
 * The images cover their bounding box exactly and are transparent where there is no data.
 */
export class ResultLayers {
    constructor(map) {
        this.map = map;
        this.overlay = null;
        this.panel = null;
        // Above the base map and below the outline of the drawn area.
        map.createPane(PANE).style.zIndex = 350;
    }

    /**
     * @param {number[]} bbox `[minLon, minLat, maxLon, maxLat]`
     * @param {{title: string, image: string, legend: object|null}[]} layers
     */
    show([west, south, east, north], layers) {
        this.clear();
        if (!layers.length) {
            return;
        }
        const bounds = [[south, west], [north, east]];
        const legend = element('div', 'layer-legend');
        const select = element('select', '');
        select.setAttribute('aria-label', 'Harita katmanı');
        select.append(...layers.map(({ title }, i) => new Option(title, i)));

        const opacity = element('input', '');
        Object.assign(opacity, { type: 'range', min: 0, max: 1, step: 0.05, value: 0.85 });
        opacity.addEventListener('input', () => this.overlay.setOpacity(opacity.value));

        const display = () => {
            const layer = layers[select.value];
            this.overlay?.remove();
            this.overlay = L.imageOverlay(`data:image/png;base64,${layer.image}`, bounds, {
                pane: PANE,
                className: 'result-overlay',
                alt: layer.title,
                opacity: opacity.value,
            }).addTo(this.map);
            legend.replaceChildren(...(layer.legend ? legendContent(layer.legend) : []));
        };
        select.addEventListener('change', display);

        this.panel = L.control({ position: 'topright' });
        this.panel.onAdd = () => {
            const panel = element(
                'div', 'layer-panel', select, legend, element('label', '', 'Görünürlük', opacity),
            );
            L.DomEvent.disableClickPropagation(panel);
            L.DomEvent.disableScrollPropagation(panel);
            return panel;
        };
        this.panel.addTo(this.map);
        display();
        this.map.fitBounds(bounds, { maxZoom: 16, ...this.roomForPanel() });
    }

    /** Keep the area beside the panel, or below it on narrow screens. */
    roomForPanel() {
        const { offsetWidth, offsetHeight } = this.panel.getContainer();
        return this.map.getSize().x > 2 * offsetWidth
            ? { paddingBottomRight: [offsetWidth, 0] }
            : { paddingTopLeft: [0, offsetHeight] };
    }

    clear() {
        this.overlay?.remove();
        this.panel?.remove();
        this.overlay = null;
        this.panel = null;
    }
}
