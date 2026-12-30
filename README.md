# job-watch

Monitor gratis de vacantes remotas de soporte de laboratorio. 

**Qué hace**
- Cada lunes lee las APIs públicas de empleo de Roche, Danaher, Abbott, Agilent, Thermo Fisher, Illumina, Qiagen (Workday) y Hologic (Oracle).
- Filtra por título (soporte, asistencia técnica, GCS, nivel 2) y descarta ventas, gerencia, campo y aplicaciones.
- Si la vacante es remota, o es de Global Customer Support, te manda un aviso al celular.
- Al terminar te manda un resumen de lo nuevo desde el resumen anterior.
- Guarda lo ya visto en `seen.json`, así que cada vacante avisa una sola vez.

**Instalación (10 minutos, todo gratis)**
1. Instala la app **ntfy** en tu celular (Android o iPhone). Suscríbete a un tema con un nombre largo e imposible de adivinar, por ejemplo `mailor-vacantes-7f3k29xq`. Ese nombre es tu "contraseña", no lo compartas.
2. Crea un repositorio **privado** en GitHub y sube estos archivos tal cual (incluida la carpeta `.github`).
3. En el repositorio, ve a Settings > Secrets and variables > Actions > New repository secret. Nombre `NTFY_TOPIC`, valor tu tema de ntfy.
4. Ve a la pestaña Actions, abre "job-watch" y pulsa **Run workflow**. La primera corrida solo guarda lo existente y no avisa. Para probar el resumen, ejecútalo con `force_digest` en `1`.
5. Desde ahí corre solo cada lunes después de las 12:17 UTC. GitHub puede atrasarlo varias horas.

**Costo.** Es gratis en un repositorio público. Una corrida dura cerca de una hora, o sea unas 4 o 5 horas al mes. El plan gratis de GitHub da 2,000 minutos al mes en repositorios privados.

**Ajustes.** Todo está en `sources.json`. Agrega una empresa copiando una línea de Workday (host, tenant y site salen de la dirección de su portal). Cambia las palabras de `queries`, `support_title`, `bad_title` y `lab_hint` para afinar.

**Límites**
- **LinkedIn y Glassdoor no se pueden automatizar.** Sus reglas lo prohíben y bloquean los robots. Usa las alertas de LinkedIn Jobs, que son gratis y llegan por correo: busca `technical support diagnostics`, filtra por Remoto y pon alerta diaria.
- **Roche no marca las vacantes como remotas.** Por eso las de GCS te avisan con la nota "revisar si es remota".
- **Siemens Healthineers, Sysmex y Werfen** no están incluidos, porque sus portales no tienen la misma API.
- **No lee salarios.** Cuando una vacante te llame la atención, revísala tú.
- Workday puede limitar las peticiones. El script espera y reintenta, y si una consulta falla la salta y sigue.


## Empresas añadidas (diciembre 2026)
- QuidelOrtho (Workday).
- Bio-Rad, Revvity y BD (lectura de su web, sección `html` de sources.json). Probado: Bio-Rad detecta "(Remote)" en el título. Revvity y BD no muestran ubicación en la lista, así que casi nunca saldrán como remotas: revisa su enlace.
- No añadidas: Waters, Bruker (iCIMS), BioFire (Jobvite), Siemens Healthineers, Sysmex, Werfen. Piden JavaScript o bloquean lectura simple.


## Análisis de cada vacante (nuevo)
El programa abre la descripción completa de cada vacante nueva que pasa el filtro de título.
Para cada una saca:
- Resumen de 1 o 2 frases de lo que haces.
- Puntos clave: remoto o híbrido, años pedidos, patrocinio de visa, idiomas, viaje, turnos, salario, palabras clave de laboratorio.
- Porcentaje estimado de llamada. Es una regla que suma y resta puntos, no una estadística. Úsalo para ordenar, no como promesa.

Dónde verlo:
- La notificación de cada alerta trae el porcentaje, el resumen y los puntos.
- El resumen semanal trae las 8 mejores por porcentaje.
- El archivo `report.md` del repo lista todas las vacantes vigentes ordenadas. Se actualiza en cada corrida.

Ajustes en `sources.json`:
- `profile`: tus años de experiencia, idiomas y palabras clave. Cambia `years` cuando acumules más.
- `alert_min_pct`: porcentaje mínimo para alertar (22 por defecto).
- `applied`: números de requisición ya aplicados. Esas vacantes se omiten. Añade los nuevos.
- `queries`: ahora 15 búsquedas, con más variantes (hotline, troubleshooting, instrument support).

Más posibilidades:
- Detecta vacantes remotas aunque el título no lo diga, leyendo la descripción.
- Penaliza idiomas que no hablas, falta de patrocinio y años por encima de los tuyos.
- Premia vacantes publicadas hace pocos días, porque las recientes tienen más chance de respuesta.
- Solo muestra en `report.md` vacantes que siguen apareciendo en la última corrida, así se ocultan las cerradas.
- Si pasa el tope de 300 análisis por corrida, el resto se analiza en la corrida siguiente.

## Perfil tomado de tu CV (dic 2026)
- `profile.platforms` lista tus plataformas (cobas, Roche, VENTANA BenchMark, Sysmex XN y SP-50). Una vacante que las nombra sube hasta 10 puntos.
- `profile.years` está en 2.
- `open_to_travel` está activo, porque tu carta dice que viajas si el rol lo pide. El viaje alto ya no resta puntos.

## Prioridad: remotas primero (dic 2026)
Cada vacante cae en un nivel.
- **A, remota confirmada.** Alerta desde 22%. Prioridad alta desde 35%.
- **B, no remota pero de 2do nivel o global** (tier 2, escalaciones, GCS, technical assistance, global support). No se descarta. Alerta desde 15%, sin prioridad alta, con la etiqueta "NO remota".
- **C, otras de soporte.** Solo aparecen en `report.md`, sin alerta.

El resumen semanal pone primero las remotas. El `report.md` tiene tres secciones en ese orden. Una vacante híbrida ya resta menos puntos (6 y no 12). Si quieres más o menos alertas de nivel B, cambia `alert_min_pct_b` en `sources.json`.

## ntfy, correo, LinkedIn y página web (dic 2026)
- **Celular (iPhone):** instala la app ntfy, pulsa +, escribe tu tema y suscríbete. Las alertas remotas llegan con prioridad alta.
- **Correo:** el secreto `NOTIFY_EMAIL` hace que las alertas remotas y el resumen semanal también lleguen a tu correo, usando el envío de ntfy.
- **Alertas de LinkedIn:** con los secretos `GMAIL_USER` y `GMAIL_APP_PASSWORD` el programa lee tus correos de `jobs-noreply@linkedin.com` desde el último resumen (mínimo 8 días). Pasan por el mismo análisis. Solo las remotas alertan al instante. Las demás van al resumen semanal y a la página.
- **Página web:** `docs/index.html` se regenera cada corrida. Filtra por remotas, 2do nivel o global, porcentaje y fuente. Trae un panel para probar celular y correo.
- **Prueba completa:** Actions, Run workflow, `test_notify` en 1. Envía una notificación al celular y otra al correo.

## Roche corre desde tu PC (dic 2026)
Workday de Roche responde 429 a los servidores de GitHub. Por eso `sources.json` marca Roche con `run_on: "pc"`.
- GitHub Actions corre con `RUNNER=actions` y omite Roche.
- Tu PC corre con `RUNNER=pc` (lo pone `ejecutar.bat`) y revisa solo Roche, desde tu conexión.
- Cada lado tiene su propio `seen.json`. La PC guarda su `report.md` en `Documents\job-watch`.
- Una fuente que da 429 dos veces seguidas se omite en esa corrida, para que el flujo no se quede esperando.
