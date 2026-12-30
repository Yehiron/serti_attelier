# Sistema de diseño del panel

Un solo archivo: `backend/apps/core/static/core/panel.css`, cargado al final por
`backend/templates/admin/base.html`. Las pantallas usan sus variables y componentes; un archivo
propio solo describe la distribución de esa pantalla.

## Variables

| Uso | Variable | Valor |
|---|---|---|
| Fondo / superficies | `--sp-bg` `--sp-surface` `--sp-soft` | `#faf9f7` `#fff` `#f5f2ed` |
| Texto | `--sp-ink` `--sp-muted` | `#212121` `#645d56` |
| Bordes | `--sp-line` `--sp-line-strong` | `#e8e5e0` `#cfc9c1` |
| Marca | `--sp-wine` `--sp-wine-dark` | `#651c32` `#4c1023` |
| Champaña | `--sp-gold` (adorno), `--sp-gold-ink` (texto y foco) | `#b49a70` `#765c2f` |
| Estados | `--sp-ok` `--sp-warn` `--sp-bad` `--sp-info`, cada uno con `-soft` | — |
| Espacios | `--sp-1` … `--sp-7` | 4, 8, 12, 16, 24, 32, 48 px |
| Toque mínimo | `--sp-tap` | 44 px |
| Movimiento | `--sp-ease` | 180 ms; se anula con «reducir movimiento» |

El champaña claro no se usa para texto: sobre blanco no alcanza el contraste mínimo.
Inter para la interfaz (16 px de base); Cormorant Garamond solo en títulos.

## Componentes

| Clase | Para qué |
|---|---|
| `sp-head`, `sp-h1`, `sp-lead` | Título de la pantalla, qué se hace aquí y su acción principal |
| `sp-btn` + `-main` `-quiet` `-danger` `-big` | Botones. Una sola acción `-main` por pantalla |
| `sp-card`, `sp-h2`, `sp-two`, `sp-split` | Bloques y columnas |
| `sp-form`, `sp-field`, `sp-hint`, `sp-error`, `sp-optional`, `sp-check`, `sp-more` | Formularios; lo poco usado va plegado en `sp-more` |
| `sp-tag[data-tone]` | Estado con texto y color, nunca solo color |
| `sp-list`, `sp-row`, `sp-table.sp-stack` | Listas; la tabla se vuelve tarjetas en el celular |
| `sp-chips`, `sp-find`, `sp-pages` | Filtros, buscador y paginación |
| `sp-note`, `sp-empty`, `sp-toast`, `sp-dialog` | Avisos, vacíos que enseñan qué hacer, confirmaciones |

Plantillas compartidas en `backend/templates/admin/includes/`: `sp_field.html`, `sp_switch.html`, `sp_pages.html`.

## Forma de escribir

Tuteo, frases cortas y el objeto por su nombre: «joya», «cliente», «Archivar». Un error dice qué
hacer. Una confirmación explica qué pasará y si se puede deshacer. «Se guardó» solo aparece
después de la respuesta del servidor.
