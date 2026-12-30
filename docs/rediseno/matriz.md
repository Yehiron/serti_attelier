# Matriz de funciones

Las rutas son relativas al panel. Estados posibles: Implementada y verificada, Implementada pendiente de verificación, Conservada y verificada, Bloqueada, Mejora futura, No aplica.


## Entrada y navegación

| Funcionalidad | Ubicación anterior | Ruta | Componente | Endpoint relacionado | Modelo de datos | Permisos | Problema de usabilidad | Nueva ubicación | Prueba de aceptación | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| Entrar y salir | Entrada | `login/` `logout/` | `admin/login.html` | — | `accounts.User` | Personal activo | Diseño Nicho ya aprobado | Igual | `admin-entry.spec.ts` | Conservada y verificada |
| Recuperar contraseña | Entrada | `password-reset/` | `accounts/views.py` | — | `accounts.User` | Pública, respuesta neutra | — | Igual | `accounts/tests` | Conservada y verificada |
| Menú | Por módulo del sistema | todas | `dashboard.py`, `admin/base.html` | — | — | Cada entrada pide su permiso | Agrupado por tecnología | Agrupado por tarea; barra inferior en celular | `test_dashboard_client.py` | Implementada y verificada |
| Buscador general | Buscador técnico | `buscar/` | `panel_views` | `buscar/` | Joyas, pedidos, clientes, ayuda | Solo muestra lo permitido | Había que entrar módulo por módulo | Barra superior | `test_dashboard_client.py` | Implementada y verificada |
| Inicio | Indicadores | `/` | `orders/home.py`, `index.html` | — | Varios | Según rol | Cifras sin acción | Tareas rápidas, pendientes con enlace y actividad | `home-panel.spec.ts` | Implementada y verificada |
| Avisos | Campana | `notifications/` | `notifications/page.html` | `notifications/unread/` `read/` | `NotificationDelivery`, pedidos | `orders.view_order` | Sin explicación al estar vacío | Campana y Configuración | `orders.spec.ts` | Implementada y verificada |

## Joyas

| Funcionalidad | Ubicación anterior | Ruta | Componente | Endpoint relacionado | Modelo de datos | Permisos | Problema de usabilidad | Nueva ubicación | Prueba de aceptación | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| Ver, buscar y filtrar joyas | Piezas | `catalog/piece/` | `piece/change_list.html` | — | `catalog.Piece` | `catalog.view_piece` | Filtros técnicos | Mis joyas | `admin-crud.spec.ts` | Implementada y verificada |
| Crear una joya | Formulario largo | `catalog/piece/` `add/` | `piece/change_form.html`, `piece-form.js` | `nueva/borrador/` `autoguardar/` | `Piece`, `PieceImage` | `add_piece` | Todo a la vez y exigía precio para guardar | Asistente de 4 pasos con guardado automático | `piece-assistant.spec.ts`, `test_piece_live.py` | Implementada y verificada |
| Fotos: varias, portada, orden, reemplazo | Pestaña Fotos | `catalog/piece/` `N/change/` | `piece-form.js` | `fotos/subir/` `fotos/estado/` `reemplazar/` | `PieceImage` | `change_piece` | Portada confusa | Paso 2 | `piece-assistant.spec.ts`, `test_photo_management.py` | Implementada y verificada |
| Video | Pestaña Fotos | igual | igual | `video/` | `Piece` | `change_piece` | — | Paso 2, opcional | `test_videos.py` | Implementada y verificada |
| Precio y oferta rápidos | Lista | `catalog/piece/` | `change_list.html` | `precio/` | `Piece` | `change_piece_price` | Celda diminuta | Botón «Precio» en cada joya | `admin-crud.spec.ts` | Implementada y verificada |
| Publicar y ocultar | Acciones | `catalog/piece/` | igual | `estado/` | `Piece` | `publish_piece` | No decía qué faltaba | Paso 4 y lista | `admin-crud.spec.ts` | Implementada y verificada |
| Registrar venta física y deshacer | No existía guiada | `inventario/` | `piece_live.py` | `vender/` `vender/deshacer/` | `PieceStatusChange` | Mismo permiso de inventario | La joya seguía a la venta | Inicio, joya e inventario | `test_piece_live.py`, `piece-assistant.spec.ts` | Implementada y verificada |
| Duplicar | Acciones | `catalog/piece/` | `catalog/admin.py` | `detail_duplicate/` | `Piece` | `add_piece` | — | Menú de la joya | `test_operating_rules.py` | Conservada y verificada |
| Archivar y recuperar | Acciones | `catalog/piece/` | `delete_choice.html` | `detail_archive/` `detail_restore/` | `Piece` | `change_piece` | Decía por error que no se podía volver a publicar | «Archivadas» | `test_piece_live.py` | Implementada y verificada |
| Eliminar para siempre | Acciones | `catalog/piece/` `N/delete/` | `delete_choice.html` | — | `Piece` | `delete_piece` | Al mismo nivel que ocultar | Última opción; pide el código | `admin-crud.spec.ts`, `test_hard_delete.py` | Implementada y verificada |
| Historial de una joya | Técnico | `catalog/piece/` `N/history/` | `piece/object_history.html` | — | `AuditLog` | `view_piece` | Mostraba datos internos | Historial en palabras simples | `test_history_render.py` | Implementada y verificada |

## Organizar joyas

| Funcionalidad | Ubicación anterior | Ruta | Componente | Endpoint relacionado | Modelo de datos | Permisos | Problema de usabilidad | Nueva ubicación | Prueba de aceptación | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| Categorías | Módulo | `catalog/category/` | `category/change_list.html` | `reordenar/` `resolver-eliminacion/` | `Category` | `change_category` | — | Organizar joyas | `category-pane.spec.ts`, `admin-crud.spec.ts` | Implementada y verificada |
| Colecciones | Módulo | `catalog/collection/` | `collection-pane.js` | `curar/` | `Collection`, `CollectionItem` | `change_collection` | — | Organizar joyas | `collection-pane.spec.ts` | Implementada y verificada |
| Piedras y materiales | Módulos | `catalog/stone/` `catalog/material/` | `change_list.html` de cada una | `reordenar/` | `Stone`, `Material` | `change_stone` `change_material` | — | Organizar joyas | `stone-pane.spec.ts`, `material-pane.spec.ts` | Implementada y verificada |

## Ventas y clientes

| Funcionalidad | Ubicación anterior | Ruta | Componente | Endpoint relacionado | Modelo de datos | Permisos | Problema de usabilidad | Nueva ubicación | Prueba de aceptación | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| Pedidos | Pedidos | `orders/order/` | `orders/change_list.html`, `inbox_detail.html` | `N/card/…` | `Order`, `OrderItem` | `orders.view_order` | Pago y entrega mezclados | Pedidos | `orders.spec.ts`, `test_stage*.py` | Implementada y verificada |
| Confirmar una transferencia | Ficha | `N/confirm-manual/` | `card_admin.py` | `confirm-manual/` | `PaymentAttempt` | `confirm_manual_payment` | — | Ficha del pedido | `purchase.spec.ts`, `orders/tests` | Conservada y verificada |
| Preparar, enviar y entregar | Ficha | `N/card/status/` | `card_admin.py` | `card/status/` | `Order` | Permiso de entrega | Mostraba pasos imposibles | Solo el siguiente paso posible | `orders/tests` | Implementada y verificada |
| Certificado, notas, correos e incidencias | Ficha | `N/certificate/` y otras | `card.html` | `card/notes/` `emails/` `incidents/` | `Order…` | `change_order` | — | Ficha del pedido | `orders/tests` | Conservada y verificada |
| Mensajes | Contacto | `inquiries/contactinquiry/` | `inbox.js` | `N/status/` | `ContactInquiry` | `change_contactinquiry` | — | Mensajes | `contact-inbox.spec.ts` | Implementada y verificada |
| Personalizaciones | Mezcladas con mensajes | `…/?bandeja=custom` | `inquiries/admin.py` | `N/encargo/` | `CustomRequest` (nueva) | `change_contactinquiry` | Sin etapa, cotización ni anticipo | Personalizaciones | `inquiries/tests` | Implementada y verificada |
| Clientes | No existía | `clientes/` | `panel_views` | — | Calculado de pedidos | `orders.view_order` | Buscar pedido por pedido | Clientes | `test_dashboard_client.py` | Implementada y verificada |
| Inventario y movimientos | Técnico | `inventario/` | `panel_views` | — | `PieceStatusChange`, `PieceReservation` | `view_piecestatuschange` | Lenguaje interno | Inventario | `test_dashboard_client.py` | Implementada y verificada |

## Página web

| Funcionalidad | Ubicación anterior | Ruta | Componente | Endpoint relacionado | Modelo de datos | Permisos | Problema de usabilidad | Nueva ubicación | Prueba de aceptación | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| Textos y fotos | Editor visual | `editor/` | `visual-editor.js` | `editor/<acción>/` | `HomePublication`, `Page` | `cms.edit_content`, publicar aparte | Botones y textos confusos | Mi página web | `cms-phase2…8.spec.ts` | Implementada y verificada |
| Mis fotografías | Biblioteca | `biblioteca/` | `media-library` | `biblioteca/api/` | `MediaAsset` | `cms.edit_content` | — | Mi página web | `media-library.spec.ts`, `cms-phase5.spec.ts` | Implementada y verificada |
| Menús, logo y colores | Editor | `editor/?document=…` | igual | igual | Documentos con versiones | `cms.edit_content` | — | Mi página web | `cms-phase6.spec.ts`, `cms-phase7.spec.ts` | Implementada y verificada |
| Páginas, traducciones y enlaces | Contenido | `cms/page/` `traducciones/` `redirecciones/` | `phase6_views.py` | — | `Page`, `Redirect` | `cms.edit_content` | Lenguaje técnico | Mi página web | `cms-phase6.spec.ts` | Implementada y verificada |
| Recuperar una versión anterior | Historial | `publicaciones/` | `cms-history` | — | `HomePublication`, `PageRevision` | Permiso de ver y publicar | — | Mi página web | `cms-phase8.spec.ts`, `cms/tests` | Implementada y verificada |

## Promociones, informes y configuración

| Funcionalidad | Ubicación anterior | Ruta | Componente | Endpoint relacionado | Modelo de datos | Permisos | Problema de usabilidad | Nueva ubicación | Prueba de aceptación | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| Cupones | Módulo | `promotions/coupon/` | `coupon/change_form.html` | — | `Coupon` | `change_coupon` | No se podía guardar con «compra mínima» vacía | Promociones | `coupons-team.spec.ts` | Implementada y verificada |
| Informes | Pedidos | `informes/` | `panel_views` | — | `Order` | `orders.view_order` | — | Informes | `test_dashboard_client.py` | Implementada y verificada |
| Datos de la tienda | Datos del sitio | `core/sitesettings/` | `core/admin.py` | — | `SiteSettings` | `change_sitesettings` | — | Configuración | `site-settings.spec.ts` | Implementada y verificada |
| Personas con acceso | Usuarios | `accounts/user/` | `user/change_form.html` | `N/password/` | `User`, `Group` | `change_user` | Casillas técnicas | Configuración | `coupons-team.spec.ts`, `accounts/tests` | Implementada y verificada |
| Quién cambió qué | Auditoría | `audit/auditlog/` | `auditlog/change_list.html` | — | `AuditLog` (inmutable) | `view_auditlog` | Lenguaje interno | Configuración | `audit-timeline.spec.ts` | Implementada y verificada |
| Ayuda | Guía | `guia/` | `core/guide.py` | — | — | Personal | Describía el panel anterior | Ayuda | `admin-guide.spec.ts` | Implementada y verificada |
| Herramientas técnicas | Al final | varias | — | — | — | Solo cuenta principal | — | Igual, ocultas para el resto | `test_dashboard_client.py` | Conservada y verificada |

## Fuera de alcance

| Funcionalidad | Ubicación anterior | Ruta | Componente | Endpoint relacionado | Modelo de datos | Permisos | Problema de usabilidad | Nueva ubicación | Prueba de aceptación | Estado |
|---|---|---|---|---|---|---|---|---|---|---|
| Página «Nuestra historia» | Contenido | — | — | — | — | — | Retirada por decisión del cliente | No vuelve | `admin-entry.spec.ts` | No aplica |
| Código de 6 dígitos al entrar | Entrada | — | — | — | — | — | Retirado por decisión expresa | No vuelve | `accounts/tests` | No aplica |
| Fotos de referencia en una personalización | — | — | — | — | — | — | Necesita decisión de privacidad | — | — | Mejora futura |
