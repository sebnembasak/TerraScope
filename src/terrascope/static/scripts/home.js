const hero = document.getElementById('hero');
const split = document.getElementById('hero-split');

function moveDivider() {
    hero.style.setProperty('--split', `${split.value}%`);
}

split.addEventListener('input', moveDivider);
// The browser may restore an earlier position of the slider.
moveDivider();
