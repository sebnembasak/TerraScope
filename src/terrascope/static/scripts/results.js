const report = document.getElementById('report');
const reportLink = document.getElementById('report-link');

function byId(id) {
    return document.getElementById(id);
}

function spinner() {
    const icon = document.createElement('span');
    icon.className = 'spinner';
    return icon;
}

/** Write a number with a fixed count of decimals, or say that there is none. */
export function fixed(value, digits = 2) {
    return value === null ? 'veri yok' : value.toFixed(digits);
}

/** Replace the content of a container with one line of text. */
export function showMessage(container, text, { busy = false, error = false } = {}) {
    const message = document.createElement('p');
    message.className = error ? 'message form-error' : 'message';
    if (error) {
        message.setAttribute('role', 'alert');
    }
    message.append(...(busy ? [spinner()] : []), text);
    container.replaceChildren(message);
}

function showReportSection(visible) {
    report.hidden = !visible;
    reportLink.hidden = !visible;
}

/** Show a report rendered by the server, whose templates escape every value. */
export function showReport(html) {
    const container = byId('report-content');
    container.innerHTML = html;
    showReportSection(true);
}

/** Disable a button and show a busy label on it until the task settles. */
export async function withBusyButton(button, label, task) {
    const content = [...button.childNodes];
    button.disabled = true;
    button.replaceChildren(spinner(), label);
    try {
        return await task();
    } finally {
        button.replaceChildren(...content);
        button.disabled = false;
    }
}

export function showImage(id, base64Png) {
    byId(id).src = `data:image/png;base64,${base64Png}`;
    showReportSection(true);
}

/** List the results as `[label, value]` rows. The first one is shown large. */
export function showStats(rows) {
    const list = document.createElement('dl');
    list.className = 'stats';
    for (const [label, value] of rows) {
        const row = document.createElement('div');
        const term = document.createElement('dt');
        const content = document.createElement('dd');
        term.textContent = label;
        content.textContent = value;
        row.append(term, content);
        list.append(row);
    }
    byId('stats').replaceChildren(list);
}

/** Show plain text whose paragraphs are separated by blank lines. */
export function showText(text) {
    byId('commentary').replaceChildren(...text.split('\n\n').map(content => {
        const paragraph = document.createElement('p');
        paragraph.textContent = content;
        return paragraph;
    }));
}

/** Show the commentary of the server without its title, which only repeats the page and the dates. */
export function showCommentary(text) {
    showText(text.slice(text.indexOf('\n\n') + 2));
}

/** Empty the output of an earlier analysis. */
export function clearResults() {
    byId('stats').replaceChildren();
    byId('report-content')?.replaceChildren();
    document.querySelectorAll('.heatmap-img').forEach(image => image.removeAttribute('src'));
    showReportSection(false);
}
