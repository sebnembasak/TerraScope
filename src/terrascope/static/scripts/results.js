function byId(id) {
    return document.getElementById(id);
}

function spinner() {
    const icon = document.createElement('i');
    icon.className = 'fas fa-sync fa-spin';
    return icon;
}

/** Replace the content of a container with one line of text. */
export function showMessage(container, text, { busy = false, error = false } = {}) {
    const message = document.createElement('p');
    message.className = 'empty-state';
    if (error) {
        message.style.color = 'var(--danger-color)';
        message.setAttribute('role', 'alert');
    }
    message.append(...(busy ? [spinner(), ' '] : []), text);
    container.replaceChildren(message);
}

/** Show a report rendered by the server, whose templates escape every value. */
export function showReport(container, html) {
    container.innerHTML = html;
}

/** Disable a button and show a busy label on it until the task settles. */
export async function withBusyButton(button, label, task) {
    const content = [...button.childNodes];
    button.disabled = true;
    button.replaceChildren(spinner(), ` ${label}`);
    try {
        return await task();
    } finally {
        button.replaceChildren(...content);
        button.disabled = false;
    }
}

export function showImage(id, base64Png) {
    byId(id).src = `data:image/png;base64,${base64Png}`;
}

/**
 * Fill the statistics table of an index analysis page.
 *
 * Each row is `[label, value, color]`. Rows with a colour are emphasised.
 */
export function showStats(title, rows) {
    const heading = document.createElement('h3');
    heading.textContent = title;
    const table = document.createElement('table');
    for (const [label, value, color] of rows) {
        const row = table.insertRow();
        row.insertCell().textContent = label;
        const content = document.createElement(color ? 'strong' : 'span');
        content.textContent = value;
        content.style.color = color ?? '';
        row.insertCell().append(content);
    }
    byId('stats').replaceChildren(heading, table);
}

/** Show multi-line plain text in the commentary box. */
export function showCommentary(text) {
    const commentary = byId('commentary');
    commentary.style.whiteSpace = 'pre-line';
    commentary.textContent = text;
}

/** Empty the statistics and images left by an earlier analysis. */
export function clearResults() {
    byId('stats').replaceChildren();
    document
        .querySelectorAll('#analysis-results .heatmap-img')
        .forEach(image => image.removeAttribute('src'));
}
