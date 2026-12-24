/** Replace the English texts of Leaflet.draw. */
export function translateDrawTools() {
    const { draw, edit } = L.drawLocal;

    Object.assign(draw.toolbar.actions, { title: 'Çizimi iptal et', text: 'İptal' });
    Object.assign(draw.toolbar.finish, { title: 'Çizimi bitir', text: 'Bitir' });
    Object.assign(draw.toolbar.undo, { title: 'Son noktayı sil', text: 'Son noktayı sil' });
    Object.assign(draw.toolbar.buttons, { polygon: 'Çokgen çiz', rectangle: 'Dikdörtgen çiz' });
    Object.assign(draw.handlers.polygon.tooltip, {
        start: 'Çizime başlamak için tıklayın.',
        cont: 'Yeni köşe eklemek için tıklayın.',
        end: 'Bitirmek için ilk noktaya tıklayın.',
    });
    draw.handlers.polyline.error = '<strong>Hata:</strong> kenarlar birbirini kesemez.';
    draw.handlers.rectangle.tooltip.start = 'Dikdörtgen çizmek için tıklayıp sürükleyin.';
    draw.handlers.simpleshape.tooltip.end = 'Bitirmek için fareyi bırakın.';

    Object.assign(edit.toolbar.actions.save, { title: 'Değişiklikleri kaydet', text: 'Kaydet' });
    Object.assign(edit.toolbar.actions.cancel, { title: 'Değişiklikleri geri al', text: 'Vazgeç' });
    Object.assign(edit.toolbar.actions.clearAll, { title: 'Bütün çizimi sil', text: 'Tümünü sil' });
    Object.assign(edit.toolbar.buttons, {
        edit: 'Çizimi düzenle',
        editDisabled: 'Düzenlenecek çizim yok',
        remove: 'Çizimi sil',
        removeDisabled: 'Silinecek çizim yok',
    });
    Object.assign(edit.handlers.edit.tooltip, {
        text: 'Köşeleri sürükleyerek çizimi değiştirin.',
        subtext: 'Geri almak için Vazgeç düğmesine tıklayın.',
    });
    edit.handlers.remove.tooltip.text = 'Silmek için çizime tıklayın.';
}
