const STORAGE_KEY = 'terrascope-credentials';

const dialog = document.getElementById('credentials-dialog');
const form = document.getElementById('credentials-form');
const message = document.getElementById('credentials-message');
const openButton = document.getElementById('credentials-button');
const removeButton = document.getElementById('credentials-remove');

/** Return the visitor's credentials, which the browser forgets when the tab is closed. */
function stored() {
    return JSON.parse(sessionStorage.getItem(STORAGE_KEY));
}

function toHeaders({ clientId, clientSecret }) {
    return {
        'X-Sentinel-Client-Id': clientId,
        'X-Sentinel-Client-Secret': clientSecret,
    };
}

/** Return the request headers that carry the visitor's credentials, if there are any. */
export function credentialHeaders() {
    const credentials = stored();
    return credentials ? toHeaders(credentials) : {};
}

function showState() {
    const active = stored() !== null;
    openButton.classList.toggle('active', active);
    openButton.title = active ? 'Kendi anahtarınız kullanılıyor' : 'Uydu verisi anahtarı';
    removeButton.hidden = !active;
}

export function openCredentialsDialog(text = '') {
    message.textContent = text;
    if (!dialog.open) {
        dialog.showModal();
    }
}

async function check(credentials) {
    const response = await fetch('/credentials/check', {
        method: 'POST',
        headers: toHeaders(credentials),
    });
    if (!response.ok) {
        const body = await response.json().catch(() => null);
        throw new Error(body?.error || 'Anahtar denenemedi. Daha sonra tekrar deneyin.');
    }
}

for (const button of document.querySelectorAll('#credentials-button, [data-open-credentials]')) {
    button.addEventListener('click', () => openCredentialsDialog());
}
document.getElementById('credentials-close').addEventListener('click', () => dialog.close());

removeButton.addEventListener('click', () => {
    sessionStorage.removeItem(STORAGE_KEY);
    form.reset();
    showState();
    dialog.close();
});

form.addEventListener('submit', async event => {
    event.preventDefault();
    if (!window.isSecureContext) {
        message.textContent = 'Anahtar yalnızca HTTPS üzerinden gönderilebilir.';
        return;
    }
    const credentials = {
        clientId: form.elements.client_id.value.trim(),
        clientSecret: form.elements.client_secret.value.trim(),
    };
    message.textContent = 'Anahtar deneniyor...';
    try {
        await check(credentials);
    } catch (error) {
        message.textContent = error.message;
        return;
    }
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(credentials));
    form.reset();
    showState();
    dialog.close();
});

showState();
