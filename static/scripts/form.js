document.getElementById('image-form').addEventListener('submit', async function (event) {
    event.preventDefault(); // Prevent the default form submission

    const bbox = document.getElementById('bbox').value.split(',').map(Number);
    const start_date = document.getElementById('start_date').value;
    const end_date = document.getElementById('end_date').value;
    const mode = document.getElementById('mode').value;

    try {
        const response = await fetch('/agricultural_analysis', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ bbox, start_date, end_date, mode }) // Make sure 'mode' is included
        });

        if (!response.ok) {document.getElementById('image-form').addEventListener('submit', async function (event) {
    event.preventDefault(); // Prevent the default form submission

    const bbox = document.getElementById('bbox').value.split(',').map(Number);
    const start_date = document.getElementById('start_date').value;
    const end_date = document.getElementById('end_date').value;
    const mode = document.getElementById('mode').value;

    try {
        const response = await fetch('/agricultural_analysis', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ bbox, start_date, end_date, mode }) // Make sure 'mode' is included
        });

        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        if (data.analysis_html) {
            document.getElementById('analysis-results').innerHTML = data.analysis_html;
        } else {
            throw new Error('Gelen veri uygun değil.');
        }
    } catch (error) {
        console.error('Hata:', error);
        document.getElementById('analysis-results').innerHTML = `<p>Bir hata oluştu: ${error.message}</p>`;
    }
});

            throw new Error(`HTTP error! status: ${response.status}`);
        }

        const data = await response.json();
        if (data.analysis_html) {
            document.getElementById('analysis-results').innerHTML = data.analysis_html;
        } else {
            throw new Error('Gelen veri uygun değil.');
        }
    } catch (error) {
        console.error('Hata:', error);
        document.getElementById('analysis-results').innerHTML = `<p>Bir hata oluştu: ${error.message}</p>`;
    }
});
