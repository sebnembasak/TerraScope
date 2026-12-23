/** Show an error in the results section and clear the output of any earlier analysis. */
function showAnalysisError(message) {
    const text = document.createElement('p');
    text.style.color = 'var(--danger-color)';
    text.textContent = message;
    document.getElementById('commentary').replaceChildren(text);
    document.getElementById('stats').replaceChildren();
    document.querySelectorAll('#analysis-results .heatmap-img').forEach(image => image.removeAttribute('src'));
}
