# Publicación pública y buscadores: qué falta y cómo hacerlo (1 dic 2026)

> Orden V5.0 §20. **Nada de esto está hecho**: no se ha comprado dominio, no hay alojamiento de producción y no se
> ha creado ninguna cuenta. Cada uno de esos pasos lo decide y lo ejecuta el autor con un adulto responsable.
> Ningún buscador garantiza indexar una página ni su posición.

## 1. Situación actual

- El portal es un artefacto de claude.ai (https://claude.ai/artifact/GWubk3YoiFoECh9rnyxjvg), compartido como
  «cualquiera con el enlace». Es una sola página con rutas por almohadilla (`#atlas`, `#motor-2d`…).
- **Para un buscador eso es una sola URL**: las rutas tras `#` no son páginas distintas. Tampoco sirve para
  Google Imágenes: las imágenes van incrustadas como `data:` y no tienen URL propia.
- Conclusión: para ser descubrible, el portal necesita una **exportación multipágina** con URL limpias e imágenes
  como archivos.

## 2. Cambios técnicos necesarios (se pueden hacer en el generador)

| Requisito | Cómo |
|---|---|
| URL limpias | Una carpeta por vista: `/atlas/`, `/motores/2d/`, `/evidencia/`… con su `index.html` |
| Títulos y descripciones únicos | `<title>` y `<meta name="description">` por página, desde el generador |
| Canonical | `<link rel="canonical" href="https://DOMINIO/ruta/">` en cada página |
| Open Graph | `og:title`, `og:description`, `og:image` (una imagen propia del proyecto, no de terceros) |
| Schema.org | `ResearchProject` para el proyecto y `SoftwareSourceCode` para el repositorio; sin inventar organización ni afiliación |
| Imágenes | Archivos con nombre descriptivo (`hc18-254-contorno-motor.png`) y texto alternativo; atribución junto a cada una |
| `sitemap.xml` | Lista de las URL públicas, generada con las rutas reales |
| `robots.txt` | `User-agent: *` / `Allow: /` / `Sitemap: https://DOMINIO/sitemap.xml` |
| HTTPS | Lo da el alojamiento |

## 3. Decisiones del autor antes de publicar

1. **Dominio** (lo compra y lo gestiona un adulto responsable).
2. **Alojamiento estático.** Opciones habituales: GitHub Pages, Cloudflare Pages, Netlify. Cuidado: con GitHub Pages
   el sitio se sirve desde el repositorio, de modo que las imágenes de HC18 y Qiu 2021 quedarían en él. Sus
   licencias (CC BY 4.0) lo permiten con atribución, pero contradice la regla actual de ADR-006 (imágenes fuera del
   repositorio). Hay que decidir entre cambiar la regla o usar un alojamiento que reciba el sitio sin pasar por git.
3. **Revisión legal** de los borradores (`LEGAL_BORRADORES.md`) y **correo propio del proyecto**.
4. **Backend (FastAPI)**: no hace falta para un portal estático con ejecuciones precalculadas; sí para ejecutar el
   motor a petición (AUDITORIA_V5 §6).

## 4. Google Search Console, cuando haya dominio

Documentación oficial citada por el mandato:

- https://developers.google.com/search/docs/fundamentals/get-on-google
- https://developers.google.com/search/docs/crawling-indexing/sitemaps/overview
- https://developers.google.com/search/docs/appearance/google-images

**[PV]** No se releyeron hoy; antes de seguir estos pasos, consultar la versión vigente.

1. **Verificar el dominio**: crear una propiedad de tipo dominio en Search Console y añadir el registro TXT que
   indique en la configuración DNS del dominio.
2. **Enviar el sitemap**: en «Sitemaps», la URL `https://DOMINIO/sitemap.xml`.
3. **Revisar la indexación**: informe de páginas. Una página nueva puede tardar días o semanas.
4. **Inspeccionar URL**: comprobar cómo ve Google una página concreta y pedir que la rastree.
5. **Corregir errores de rastreo**: páginas bloqueadas, 404, redirecciones.
6. **Imágenes**: que tengan URL propia, texto alternativo y estén en páginas indexables.
7. **Rendimiento**: consultas, clics e impresiones, una vez que haya datos.

## 5. Qué no se afirmará

Que el sitio está publicado, hasta comprobar la URL pública funcionando. Que aparecerá en Google, o en qué posición.
