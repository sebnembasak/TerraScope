const buttons = document.querySelectorAll('.tab-button');
const panels = document.querySelectorAll('.tab-content');

for (const button of buttons) {
    button.addEventListener('click', () => {
        for (const other of buttons) {
            other.classList.toggle('active', other === button);
        }
        for (const panel of panels) {
            panel.style.display = panel.id === button.dataset.tab ? 'block' : 'none';
        }
    });
}
