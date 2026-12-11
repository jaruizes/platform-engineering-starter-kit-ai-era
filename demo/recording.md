# Grabar los episodios

Cada episodio se puede grabar como un vídeo independiente de 3 a 10 minutos y reutilizarlo como activo: en presentaciones, en propuestas o como material de autoformación.

## La estructura de cada vídeo

```mermaid
flowchart LR
  p["Problema<br/>~20 s"] --> a["Acción<br/>lo que hace la persona o el agente"] --> e["Evidencia<br/>lo que la plataforma registró, bloqueó o verificó"] --> m["Mensaje<br/>una frase"]
```

- **Problema.** Una situación que el público reconoce, sin hablar todavía de la plataforma. Cada guion la trae en *La historia*.
- **Acción.** Lo que se pide, con palabras de negocio («necesito un entorno para probar esto»), no con comandos.
- **Evidencia.** Es lo que diferencia la demo. No basta con que algo se cree: hay que enseñar *quién* lo pidió, *por qué* se bloqueó o *qué* se comprobó. Cada guion trae una lista de evidencias que deben verse en pantalla.
- **Mensaje.** Una sola frase, la misma que aparece al principio del guion. Se puede poner como rótulo final.

## Antes de grabar

- [ ] La plataforma está levantada y `make info` responde. Si llevaba días encendida, vuelve a ejecutar `make up` (es idempotente).
- [ ] `make demo-reset` justo antes de cada toma.
- [ ] Lo lento, precalentado: el portal abierto una vez, los pipelines de `main` de los repositorios de ejemplo terminados (episodios 9 y 10) y la tienda arriba (episodio 11).
- [ ] Acceso al modelo comprobado para los episodios 🔑 (`make info`, sección *Platform agents*).
- [ ] Una ventana privada del navegador por persona, con la sesión ya iniciada.
- [ ] Terminal con letra grande (18 pt o más), fondo claro u oscuro según el estilo de la serie, sin historial personal visible.
- [ ] Claude Code arrancado en la raíz del repositorio con los servidores conectados (`/mcp` los muestra en verde).
- [ ] Notificaciones del sistema desactivadas.

## Durante la grabación

- **Graba siempre en AWS**, con la dirección del balanceador visible: transmite que es una plataforma real y no un portátil.
- **No cortes los tiempos de espera, aceléralos** (pipelines, Argo CD, el agente trabajando). El público tiene que ver que pasa de verdad.
- **Lee el prompt en voz alta** antes de enviarlo al agente, o muéstralo como rótulo.
- **Señala la evidencia**: haz zoom o resalta la anotación, el evento o la línea del log. Si no se ve, no ha pasado.
- **Un fallo controlado vale más que un éxito**: los rechazos (equipo equivocado, entorno demasiado grande, gate en rojo) son lo más convincente.

## Lo que nunca debe salir en el vídeo

- La salida completa de `make info`: imprime contraseñas y el token del servidor MCP del portal. Graba solo la parte de las URLs o difumina el resto.
- Claves de AWS o del modelo (`env`, `export`, ficheros `.state`).
- El contenido de `bootstrap/aws/.state/`.

## Después de grabar

- **Nombra los vídeos con el episodio y la versión del repositorio**, por ejemplo `ep03-guardarrailes-v2026.12-<commit>.mp4`. Cuando cambie un Golden Path o una política, sabrás qué vídeos rehacer.
- Guarda junto al vídeo el prompt exacto y las notas de edición (qué se aceleró y qué se recortó).
- `make down` cuando termines la sesión de grabación: cuesta unos 0,55 USD por hora encendida.

## Edición

| Elemento | Recomendación |
|---|---|
| Rótulo inicial | Número y título del episodio, y el problema en una frase |
| Rótulos durante el vídeo | Quién actúa (persona o agente, y para quién), sobre todo al cambiar de ventana |
| Velocidad | 4× a 8× en pipelines y en el trabajo del agente, con un indicador de «acelerado» |
| Rótulo final | El mensaje del episodio y el enlace al repositorio |
| Duración | Si pasa de 10 minutos, divide el episodio: cada guion dice dónde se puede cortar |
