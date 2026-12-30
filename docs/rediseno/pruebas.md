# Resultados de pruebas

Corridas del 30 de diciembre de 2026 sobre la versión final, en el entorno de desarrollo y con pagos simulados.

- **Navegador, suite completa:** 213 pasan, 0 fallan, 35 no aplican (son solo de computador o solo de celular).
- **Servidor:** 1.630 pasan, 0 fallan, 13 omitidas.
- **Tienda, pruebas unitarias:** 112 pasan.

Tras la suite de navegador solo cambiaron los textos y las imágenes de Ayuda; se repitieron las
pruebas del servidor. En una corrida parcial anterior, `media-library` y `orders` fallaron en celular por
tiempo de espera; pasaron solas y en la suite completa, sin cambios. No se encontró la causa.

## Las 50 pruebas pedidas

| # | Prueba | Cómo se comprobó | Resultado |
|---|---|---|---|
| 1 | Iniciar sesión | `session.spec.ts`, `admin-entry.spec.ts` | Pasa |
| 2 | Cerrar sesión | `session.spec.ts` | Pasa |
| 3 | Recuperar contraseña | `test_password_reset_*` | Pasa |
| 4 | Crear una joya | `piece-assistant.spec.ts` | Pasa |
| 5 | Guardar un borrador | `piece-assistant.spec.ts`, `test_autosave_*` | Pasa |
| 6 | Recuperar un borrador | `piece-assistant.spec.ts` (recarga), `session.spec.ts` | Pasa |
| 7 | Subir varias fotos | `piece-assistant.spec.ts` | Pasa |
| 8 | Elegir portada | `piece-assistant.spec.ts` | Pasa |
| 9 | Reordenar fotos | `piece-assistant.spec.ts`, `test_photos_upload_order_cover_replace_and_delete` | Pasa |
| 10 | Cambiar el precio | `daily-tasks.spec.ts`, `admin-crud.spec.ts` | Pasa |
| 11 | Cambiar la categoría | `piece-assistant.spec.ts`, `admin-crud.spec.ts` | Pasa |
| 12 | Agregar características | `piece-assistant.spec.ts` | Pasa |
| 13 | Publicar | `piece-assistant.spec.ts` | Pasa |
| 14 | Ver la joya en la tienda | `piece-assistant.spec.ts` | Pasa |
| 15 | Ocultar | `admin-crud.spec.ts` | Pasa |
| 16 | Duplicar | `test_duplicate_*` | Pasa |
| 17 | Archivar | `test_archived_*` | Pasa |
| 18 | Recuperar una archivada | `test_archived_piece_comes_back_as_draft` | Pasa |
| 19 | Buscar | `daily-tasks.spec.ts`, `test_search_*` | Pasa |
| 20 | Filtrar | `test_list_pagination_tabs_search_and_check` | Pasa |
| 21 | Categorías | `category-pane.spec.ts`, `admin-crud.spec.ts` | Pasa |
| 22 | Colecciones | `collection-pane.spec.ts`, `admin-crud.spec.ts` | Pasa |
| 23 | Contenido de la portada | `cms-phase4.spec.ts` | Pasa |
| 24 | Joyas destacadas | Colección de la portada: `cms-phase4.spec.ts` | Pasa |
| 25 | Traducciones | `cms-phase6.spec.ts` | Pasa |
| 26 | Pedido de prueba | `purchase.spec.ts` | Pasa |
| 27 | Pago aprobado | `purchase.spec.ts` (simulador) | Pasa |
| 28 | Pago rechazado | `purchase.spec.ts` | Pasa |
| 29 | Pago cancelado o tardío | `test_cancel_and_late_payment`, `test_late_payment_*` | Pasa |
| 30 | Compra simultánea | `test_concurrent_reservations_exactly_one_wins`, `test_sale_in_person_and_online_checkout_at_the_same_time_have_one_winner` | Pasa |
| 31 | Inventario después de vender | `daily-tasks.spec.ts`, `purchase.spec.ts` | Pasa |
| 32 | Historial de movimientos | `test_sale_in_person_and_its_correction` | Pasa |
| 33 | Persistencia al recargar | `piece-assistant.spec.ts`, `admin-crud.spec.ts` | Pasa |
| 34 | Pérdida de conexión | `piece-assistant.spec.ts` | Pasa |
| 35 | Doble clic | `piece-assistant.spec.ts`, `test_exact_publish_double_click_and_pending_selector` | Pasa |
| 36 | Formularios incompletos | `coupons-team.spec.ts`, `piece-assistant.spec.ts` | Pasa |
| 37 | Fotos demasiado grandes | `test_gif_truncated_and_size_limits`, `test_limits_bytes_and_pixels` | Pasa |
| 38 | Archivos que no son fotos | `piece-assistant.spec.ts`, `test_bad_photos_explain_the_problem` | Pasa |
| 39 | Sesión vencida | `session.spec.ts` | Pasa |
| 40 | Límites por rol | `coupons-team.spec.ts`, `test_*_permissions` | Pasa |
| 41 | Registros relacionados | `admin-crud.spec.ts` (categoría con joyas, joya con pedido) | Pasa |
| 42 | Sin errores 500 | Recorrido de 43 pantallas en 9 anchos | Pasa |
| 43 | Botones, enlaces, formularios y ventanas | 385 enlaces internos abiertos; suite completa | Pasa |
| 44 | Consola del navegador | Recorrido y suite completa | Pasa |
| 45 | Red | Recorrido: ninguna respuesta de error | Pasa |
| 46 | Compilación de producción | Imágenes de producción de tienda y panel compiladas (`docker build --target runtime`), con los archivos estáticos incluidos. No se levantaron como sitio completo | Pasa |
| 47 | Tienda pública intacta | `browsing`, `navigation`, `responsive`, `seo`, `visual-stability` | Pasa |
| 48 | Accesibilidad | axe WCAG 2.2 AA en 43 pantallas, computador y celular | Pasa |
| 49 | Celular y tableta | 360, 390, 430, 768, 1024, 1280, 1440, 1920 px y zoom 200 % | Pasa |
| 50 | Regresión completa | Suite completa | Pasa |

## Mediciones

Tiempo que tarda el panel, medido por `daily-tasks.spec.ts` en el computador de desarrollo. **No
incluye lo que tarda una persona en leer y escribir**: eso solo se sabe viendo a alguien usarlo.

| Tarea desde Inicio | Toques | Espera del panel | Meta pedida |
|---|---|---|---|
| Encontrar una joya | 1, más escribir | 0,3 s | 10 s |
| Consultar un pedido | 1 | 0,4 s | 10 s |
| Cambiar un precio | 4, más escribir | 0,7 s | 20 s |
| Cambiar una foto | 4, más elegir la foto | 0,7 s | 30 s |
| Marcar como vendida | 4, más escribir | 0,6 s | 15 s |

La meta de «máximo 2 interacciones» se cumple para llegar a cada tarea, **no para terminarla**:
cambiar precio, cambiar foto y vender piden buscar la joya y confirmar. La confirmación de una venta
se dejó a propósito, porque saca la joya de la tienda.

## Errores encontrados y corregidos

| Error | Estaba antes del rediseño | Solución |
|---|---|---|
| Entrar desde un favorito a la página de acceso llevaba a «Esta página no está en el atelier» | Sí, está en vivo | La entrada recuerda que el destino es el panel |
| Tras volver a entrar en otra pestaña, una pantalla abierta no podía guardar en producción | Sí | El permiso de guardado se renueva solo |
| El editor decía «Error de conexión» cuando la sesión había vencido | Sí | Explica qué hacer y conserva lo escrito |
| No se podía crear un cupón con «compra mínima» vacía | Sí | Vacío significa sin mínimo |
| En un cupón, «50.000» se podía leer como cincuenta | Sí | Se lee como cincuenta mil |
| Un texto decía que una joya archivada no se podía volver a publicar | Sí | Texto corregido |
| Dos enlaces de «Quién cambió qué» llevaban a una página sin permiso | Sí | Llevan a «Versiones anteriores» |
| Pedidos saltaba al cargar en celular | No, apareció en el rediseño | La letra de títulos se espera antes de mostrar la página |

Fallo conocido antes de empezar: `cms-phase4` (carrusel) falló una vez por tiempo de espera en la
línea base y pasó en las corridas posteriores.

## Lo que no se pudo comprobar

- **Prueba con una persona real.** El recorrido lo hizo el equipo técnico; no reemplaza ver a quien va a administrar la tienda.
- **Lector de pantalla.** Se revisó con axe y teclado, no con VoiceOver.
- **Pago real de Wompi.** Las pruebas usan el simulador. No se hizo ningún cobro.
- **Celular físico.** Se usó un celular simulado (Chrome). Falta probar en Safari de iPhone.
- **Imágenes de producción en marcha.** Compilan bien, pero todo se probó sobre el entorno de desarrollo.
