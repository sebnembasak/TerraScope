import { credentialHeaders, openCredentialsDialog } from './credentials.js';

const CREDENTIAL_ERRORS = ['CREDENTIALS_REQUIRED', 'CREDENTIALS_REJECTED'];

/**
 * POST a JSON payload and return the parsed response.
 *
 * Every failure is thrown as an Error whose message can be shown to the user. When the credentials
 * are the problem, the dialog for entering them opens as well.
 */
export async function postJSON(url, payload) {
    let response;
    try {
        response = await fetch(url, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json', ...credentialHeaders() },
            body: JSON.stringify(payload),
        });
    } catch {
        throw new Error('Sunucuya ulaşılamadı. Bağlantınızı kontrol edip tekrar deneyin.');
    }

    const data = await response.json().catch(() => null);
    if (!response.ok) {
        if (CREDENTIAL_ERRORS.includes(data?.code)) {
            openCredentialsDialog(data.error);
        }
        throw new Error(data?.error || `Sunucu hatası (${response.status}).`);
    }
    if (data === null) {
        throw new Error('Sunucudan beklenmeyen bir yanıt geldi.');
    }
    return data;
}
