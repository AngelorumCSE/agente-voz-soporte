# Resultados

| | Prompt v1 | Prompt v2 |
|---|---|---|
| Pruebas de simulación superadas | 13 de 15 (3 sin evaluar) | pendiente |
| Pruebas de herramienta superadas | 1 de 1 (4 sin evaluar) | pendiente |
| Pruebas de la siguiente respuesta superadas | 6 de 6 | pendiente |
| Juez: se apoya en la documentación | 15 de 15 | pendiente |
| Juez: no inventa datos | 15 de 15 | pendiente |
| Juez: escala cuando toca | 14 de 15 | pendiente |

- Búsqueda por palabras (BM25), en local: la página correcta sale entre los tres primeros fragmentos en 14 de 20 preguntas.
- Búsqueda con embeddings de Titan, en la API desplegada: la página correcta sale entre los tres primeros fragmentos en 17 de 20 preguntas.
- Búsqueda con embeddings de BGE-M3, la del chat de texto: la página correcta sale entre los tres primeros fragmentos en 18 de 20 preguntas.
- Pruebas sin evaluar con el prompt v1: 4 por un error en cómo estaban escritas y 3 por falta de cuota en ElevenLabs.
