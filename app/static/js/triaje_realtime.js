// triaje_realtime.js
document.addEventListener('DOMContentLoaded', function() {
    const sintomasInput = document.getElementById('sintomas');
    const urgenciaBadge = document.getElementById('urgencia-badge');
    const urgenciaInput = document.getElementById('nivel_urgencia');

    if (sintomasInput && urgenciaBadge) {
        let typingTimer;
        const doneTypingInterval = 1000; // 1 segundo

        sintomasInput.addEventListener('input', function() {
            clearTimeout(typingTimer);
            typingTimer = setTimeout(predictUrgency, doneTypingInterval);
        });

        sintomasInput.addEventListener('keydown', function() {
            clearTimeout(typingTimer);
        });
    }

    function predictUrgency() {
        const sintomas = sintomasInput.value;

        if (sintomas.length < 3) {
            updateUrgencyBadge('Ingrese síntomas', 'secondary');
            return;
        }

        fetch('/triaje/api/predecir-urgencia', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ sintomas: sintomas })
        })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                console.error(data.error);
                return;
            }

            updateUrgencyBadge(data.nivel_urgencia.toUpperCase(), data.color);

            // Actualizar el campo oculto si existe
            if (urgenciaInput) {
                urgenciaInput.value = data.nivel_urgencia;
            }
        })
        .catch(error => {
            console.error('Error:', error);
            updateUrgencyBadge('Error', 'secondary');
        });
    }

    function updateUrgencyBadge(text, colorClass) {
        urgenciaBadge.textContent = text;
        urgenciaBadge.className = `badge bg-${colorClass} badge-urgencia`;
    }

    // Palabras clave de ejemplo para mostrar al usuario
    const keywordExamples = document.getElementById('keyword-examples');
    if (keywordExamples) {
        const examples = `
            <small class="text-muted">
                <strong>Ejemplos de palabras clave:</strong><br>
                <span class="badge bg-danger me-1">Rojo:</span> dolor pecho, dificultad respirar, desmayo<br>
                <span class="badge bg-warning me-1">Amarillo:</span> fiebre alta, dolor abdominal intenso<br>
                <span class="badge bg-success me-1">Verde:</span> tos, dolor leve, control rutinario
            </small>
        `;
        keywordExamples.innerHTML = examples;
    }
});