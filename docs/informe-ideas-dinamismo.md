# Informe: ideas para un bot CRTM más dinámico

Fecha: 2026-12-05 · Rama analizada: `refactor`

## 0. Punto de partida

Estado actual:

- UI 100 % comandos + `InlineKeyboard` + modo inline. Sin ubicación, sin mapas y sin Mini App.
- Caché diaria (`catalog/loaders.py`) **descarta datos que ya tenemos**:

| Fuente cruda | Trae | La caché guarda |
|---|---|---|
| Metro | lat/lon, línea, zona | lat/lon ✅ |
| Cercanías (`CercaniasStationElement`) | lat/lon, líneas, color hex | id, nombre, líneas ❌ coords/colores |
| EMT / Interurbanos (`BusLineElement`) | paradas con lat/lon, secuencias por sentido, **polilíneas codificadas** (`BusRouteShape`) | id, nombre, códigos de ruta ❌ |
| BiciMAD | GeoJSON (lon, lat) | número, id, nombre ❌ |

**Conclusión:** casi todo lo de abajo (cercanía, mapas y rutas) no pide APIs nuevas. Basta con dejar de tirar datos al cargar la caché. Es el paso 0 de cualquier plan.

---

## 1. Ubicación nativa en el chat (sin Mini App)

Coste bajo e impacto alto. Funciona en todos los clientes.

### 1.1 «📍 Paradas cerca de mí»
- `ReplyKeyboardMarkup` con un `KeyboardButton(request_location=True)` en `/menu` o `/cerca`.
- Un `MessageHandler(filters.LOCATION)` calcula la distancia (haversine) sobre la caché.
  - ~15-20k paradas: un barrido lineal tarda menos de 10 ms. Si hiciera falta, se usa una rejilla de cubos de ~500 m. Sin dependencias nuevas (KISS).
- Respuesta: las N paradas más cercanas, agrupadas por transporte (🚇 Metro, 🚆 Cercanías, 🚌 EMT, 🚍 Interurbano, 🚲 BiciMAD), con su distancia y un botón inline que lleva a la vista de tiempos de llegada que ya existe.
- Filtros inline: `[Todos] [Metro] [Bus] [Cercanías] [Bici]` y radio `[300 m] [600 m] [1 km]`.
- La ubicación **no se guarda**. Hay que actualizar `/privacidad`.

### 1.2 Ubicación en tiempo real (live location)
- Si el usuario comparte su ubicación en tiempo real, Telegram envía un `edited_message` con cada nueva posición.
- Caso de uso: un mensaje fijo que se edita solo con «parada más cercana y próximas llegadas» mientras caminas. Se limita a 1 edición cada 30-60 s para no saturar las APIs.

### 1.3 `sendVenue` / `sendLocation`
- En la vista de una parada, un botón «🗺️ Ver en mapa» envía un `venue` (nombre + dirección + coordenadas). Al pulsarlo se abre la navegación nativa del móvil (Google Maps/Apple Maps).

### 1.4 Modo inline con ubicación
- Activar `/setinlinegeo` en BotFather. Así `@crtmadrid_bot` (con la consulta vacía) recibe `inline_query.location` y devuelve las paradas cercanas en **cualquier chat**. Ejemplo: «quedamos aquí, el bus pasa en 4 min».

---

## 2. Telegram Mini App (WebApp): la gran mejora

### 2.1 Puntos de entrada
- **Menu button** del bot → Mini App (`setChatMenuButton` con `MenuButtonWebApp`).
- **Main Mini App** configurada en BotFather: aparece en el perfil del bot y se abre con el enlace directo `t.me/crtmadrid_bot/app?startapp=<param>`. Sirve para compartir enlaces profundos: `startapp=stop_emt_1234` o `startapp=line_emt_27`.
- Botones `InlineKeyboardButton(web_app=...)` contextuales. Ejemplo: en la vista de una parada, «Abrir en mapa» abre la Mini App ya centrada en esa parada.
- Acceso directo en la pantalla de inicio (`addToHomeScreen`) y pantalla completa (`requestFullscreen`): el bot pasa a parecer una app nativa.

### 2.2 Pantallas propuestas

1. **Mapa de paradas cercanas**
   - MapLibre GL o Leaflet, con clustering de marcadores.
   - Ubicación con el `LocationManager` de la Mini App, o con `navigator.geolocation` como alternativa.
   - Capas que se activan por separado: Metro, Cercanías, EMT, Interurbanos, BiciMAD (con colores de disponibilidad: verde/ámbar/rojo según bicis y anclajes libres).
   - Al tocar un marcador se abre una ficha inferior con las llegadas en tiempo real, ⭐ para añadir a favoritos y «Cómo llegar» (enlace a la navegación nativa).
2. **Navegación libre**: se mueve el mapa y se cargan las paradas del área visible (bbox). No hace falta ubicación, así que vale para «¿qué hay cerca del sitio al que voy?».
3. **Rutas de bus**
   - Se pinta la polilínea por sentido (`encoded_polyline`, ya disponible) y las paradas ordenadas (`BusDirectionSequence`).
   - Selector de sentido ⇄. Al pulsar una parada se ven sus llegadas.
   - Lista vertical tipo «diagrama de línea» con las paradas, al estilo de las apps de transporte.
4. **Líneas de Metro/Cercanías**: lo mismo, con el color oficial de cada línea (`hex_color` de Cercanías; tabla fija para Metro).
5. **Planos oficiales**: visor con zoom (pinch) de los planos esquemáticos de Metro, Cercanías y Metro Ligero, y de los planos zonales del CRTM. Se pueden ver en PDF/imagen sin salir de Telegram.
6. **Horarios de bus interurbano**: enlace o visor del PDF oficial de horarios de cada línea (CRTM). Alternativa más avanzada: horarios teóricos desde GTFS (ver §4).
7. **Favoritos**: la misma BD que el bot. Se reordenan arrastrando y se renombran en línea, con widgets de «próximas llegadas» de todos los favoritos a la vez (dashboard).

### 2.3 Detalles de UX de la Mini App
- `themeParams` para seguir el tema claro/oscuro de Telegram.
- `HapticFeedback` al marcar un favorito.
- `MainButton`/`SecondaryButton` para las acciones principales.
- `BackButton` nativo.
- `CloudStorage`/`DeviceStorage` solo para preferencias de UI (capas activas, último zoom). Los favoritos siguen en la BD.
- `sendData` no hace falta: la Mini App habla directamente con nuestro backend.

### 2.4 Arquitectura (KISS)

```
Telegram ──webhook──▶  servidor HTTP único (contenedor actual)
Mini App ──HTTPS────▶   ├─ POST /<webhook>         → PTB Application.update_queue
                        ├─ GET  /app/*             → estáticos (HTML/JS/CSS)
                        ├─ GET  /api/stops.geojson → generado 1×/día desde la caché
                        ├─ GET  /api/routes/<id>   → polilínea + paradas
                        └─ GET  /api/arrivals/...  → reutiliza los clientes actuales
```

- Hoy `run_webhook()` de PTB levanta su propio servidor (tornado) y no permite añadir rutas. Opción recomendada: el patrón «custom webhook» de PTB con **Starlette + uvicorn**, que da un solo proceso, un solo puerto (8080) y la misma red de traefik.
- **Seguridad**: validar `initData` (HMAC-SHA256 con el token del bot) en cada llamada a `/api/*` y reutilizar el `_auth_gate` (`admin_ids`) mientras el bot siga siendo privado. Rate limit por `user_id`.
- **Frontend**: sin framework pesado. HTML + JS vanilla, o Preact sin build, + MapLibre. Todo estático y servido desde el contenedor (el FS de solo lectura no es problema).
- **Teselas del mapa**: no usar `tile.openstreetmap.org` en producción (su política de uso lo prohíbe con tráfico de apps). Opciones: OpenFreeMap (gratis, vectorial), MapTiler/Stadia (con clave) o PMTiles de Madrid autoalojado (~100-200 MB, cero dependencias externas).
- **Datos estáticos**: GeoJSON por transporte, generado en el job diario (`load_cache`). Se sirve con ETag y caché HTTP. Las llegadas siempre en vivo.

---

## 3. Mapas y planos en el chat (sin Mini App)

- **`/planos`**: se envían los PDF/PNG oficiales (Metro, Cercanías, Metro Ligero, zonas tarifarias).
  - Se guarda el `file_id` tras el primer envío para no volver a subirlos.
  - Un job semanal comprueba si cambia el `ETag`/hash en la web oficial y, si cambia, invalida el `file_id`. Así los planos siempre están **actualizados**.
- **Imagen de ruta**: imagen estática de la ruta de un bus generada en el servidor (p. ej. la librería `staticmap` + teselas). Es más pesado que la Mini App: solo merece la pena si se quiere un resultado útil sin abrir la WebApp.
- **Ruta en texto**: `/linea 27` → lista de paradas por sentido con botones paginados que llevan a sus llegadas. Coste casi nulo: los datos ya están en el JSON.

---

## 4. Datos nuevos que valdría la pena incorporar

| Fuente | Qué aporta | Uso |
|---|---|---|
| GTFS estático CRTM (portal de datos abiertos) | horarios teóricos, shapes, calendarios de Metro, ML, Cercanías, interurbanos y EMT | horarios cuando no hay tiempo real, «último bus», planificador |
| GTFS-RT de Renfe Cercanías (data.renfe.com) | posiciones de los trenes y retrasos en tiempo real | **trenes moviéndose en el mapa**, alertas de retraso |
| Avisos/incidencias de Metro, EMT y CRTM | cortes, obras, ascensores fuera de servicio | avisos y suscripciones por línea |
| EMT MobilityLabs | incidencias y, según el endpoint, datos de las paradas | complemento del bus urbano |
| Metro Ligero | no se cubre hoy | completar la red |

> Antes de integrar cada fuente hay que verificar la licencia y las condiciones de uso.

---

## 5. Dinamismo en el chat (además de mapas)

- **Mensajes «vivos»**: botón «🔄 Auto (5 min)». El bot edita el mensaje de llegadas cada 30 s con el `JobQueue` durante X minutos y después se detiene solo.
- **Avisos de llegada**: «Avísame cuando falten 5 min para el 27 en la parada 1234». Es un job único que relanza la consulta y envía una notificación.
- **Rutinas programadas**: «L-V a las 8:10, mándame mis favoritos de casa». Pide una tabla nueva en la BD (`schedules`) y una migración en `scripts/migrate_db.py`.
- **Suscripción a incidencias** por línea (depende de §4).
- **Donaciones con Telegram Stars** (`sendInvoice` con moneda `XTR`), además de ko-fi: no sale de Telegram.
- **Mejor descubrimiento**:
  - Mensaje `/start` con un onboarding de 3 pasos: «comparte tu ubicación», «añade un favorito» y «abre el mapa».
  - `setMyDescription`/`setMyShortDescription` cuidados.
  - Comandos por ámbito (`BotCommandScope`).
- **Reacciones del bot** (`setMessageReaction`) como confirmación ligera. Ejemplo: ⭐ al guardar un favorito, en lugar de mandar un mensaje nuevo.
- **Botones con estilo/color y emoji personalizado**: las versiones recientes de la Bot API lo permiten (verificar la versión y si PTB ≥ 22.x lo soporta antes de planificarlo).

---

## 6. Hoja de ruta propuesta

| Fase | Contenido | Esfuerzo | Valor |
|---|---|---|---|
| **F0** | Guardar en la caché lat/lon de todas las paradas, secuencias, shapes y colores. Utilidad `nearest(lat, lon, radius, kinds)` | S | habilita todo lo demás |
| **F1** | §1.1 paradas cercanas + §1.3 venue + §3 `/linea` en texto + `/planos` con `file_id` | S-M | alto e inmediato |
| **F2** | §1.4 inline geo + §5 mensajes vivos y avisos de llegada | S-M | alto |
| **F3** | Servidor Starlette (webhook + API + estáticos), validación de `initData`, Mini App v1: mapa de cercanía, navegación libre y ficha de llegadas | L | muy alto |
| **F4** | Mini App v2: rutas de bus/Metro/Cercanías, visor de planos, dashboard de favoritos | M | alto |
| **F5** | GTFS + GTFS-RT de Renfe (trenes en vivo), incidencias y suscripciones, rutinas programadas | L | medio-alto |

S = 1-2 días · M = 3-5 días · L = 1-2 semanas (estimación orientativa).

## 7. Riesgos y decisiones abiertas

1. **Teselas del mapa**: proveedor externo gratuito o PMTiles autoalojado (privacidad y coste frente a tamaño de la imagen y mantenimiento).
2. **Servidor HTTP**: migrar de `run_webhook()` a Starlette+uvicorn cambia `main.py` y el Dockerfile. Conviene hacerlo en su propio plan.
3. **Cuotas de las APIs** (MBC, Metro, EMT): el mapa puede multiplicar las consultas de llegadas. Hace falta caché de llegadas de 15-30 s por parada y rate limit por usuario.
4. **Privacidad**: la ubicación nunca se persiste ni se registra en logs. Hay que actualizar `/privacidad`.
5. **Bot privado** (`_auth_gate` por `admin_ids`): la Mini App debe aplicar el mismo filtro vía `initData`.
6. **Licencias**: planos y PDF oficiales (CRTM/Metro/Renfe). Enlazar o servir copia según sus condiciones.
