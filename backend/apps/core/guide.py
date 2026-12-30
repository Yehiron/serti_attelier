"""Content of the dashboard user guide («Guía de uso»), in plain Spanish.

One source for the page, its search and its printable version. A topic is shown only to people
whose role can use that screen. Text accepts **bold**; everything else is escaped.
Button names must match the screens: update them here when a label changes.
"""
# ruff: noqa: RUF001 -- the multiplication sign is intended in photo sizes.

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from django.contrib import admin
from django.http import HttpRequest
from django.template.response import TemplateResponse
from django.urls import reverse
from django.utils.html import escape
from django.utils.safestring import SafeString, mark_safe

VIEW_ORDERS = "orders.view_order"
CATALOG = "catalog.view_piece"
COMMERCIAL = "catalog.publish_piece"
WEB = "cms.edit_content"


@dataclass(frozen=True)
class Topic:
    slug: str
    title: str
    summary: str
    steps: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()
    warning: str = ""
    link: str = ""  # URL name of the screen
    query: str = ""
    link_label: str = ""
    image: str = ""  # core/guide/<image>.webp
    image_alt: str = ""
    table: tuple[tuple[str, ...], ...] = ()
    permission: str = ""


@dataclass(frozen=True)
class Chapter:
    title: str
    icon: str
    topics: tuple[Topic, ...] = field(default_factory=tuple)


CHAPTERS: tuple[Chapter, ...] = (
    Chapter(
        "Para empezar",
        "flag",
        (
            Topic(
                "entrar",
                "Entrar al panel",
                "Tu usuario, tu contraseña y el código del celular.",
                (
                    "Abre la dirección del panel que te entregaron y guárdala en favoritos. "
                    "No la publiques ni la compartas.",
                    "Escribe tu usuario y tu contraseña.",
                    "La primera vez verás un código QR. Escanéalo con una aplicación de "
                    "autenticación, como Google Authenticator, y escribe el código de 6 números.",
                    "Desde entonces, cada vez que entres te pedirá el código que muestra "
                    "la aplicación.",
                ),
                (
                    "El menú está a la izquierda. En el celular se abre con el botón de arriba "
                    "a la izquierda.",
                    "Cada persona debe tener su propio usuario. Así queda claro quién hizo "
                    "cada cambio.",
                ),
                "Nunca compartas tu contraseña ni el código de 6 números, aunque te digan que "
                "es soporte.",
            ),
            Topic(
                "cada-dia",
                "Tu rutina de cada día",
                "Cinco minutos en la mañana y otros cinco en la tarde.",
                (
                    "Entra a **Inicio** y mira **Pendientes para hoy**: ahí está lo que "
                    "necesita atención.",
                    "En **Pedidos**, revisa **Por preparar** y **Pagos manuales por confirmar**.",
                    "Responde los **Mensajes de contacto** que estén sin responder.",
                    "Mira la campana de arriba a la derecha: avisa cuando llega un pedido.",
                    "Entra a la tienda con **Ver tienda** y confirma que todo se vea bien.",
                ),
                link="admin:index",
                link_label="Ir a Inicio",
                image="inicio",
                image_alt="Pantalla de inicio con ventas, pendientes y mensajes",
            ),
        ),
    ),
    Chapter(
        "Pedidos y mensajes",
        "shopping_bag",
        (
            Topic(
                "preparar-enviar",
                "Preparar y enviar un pedido",
                "Desde que se aprueba el pago hasta que la clienta lo recibe.",
                (
                    "Entra a **Pedidos** y elige uno en la lista. El detalle se abre al lado.",
                    "Comprueba que diga **Pagado**. Si no, no lo prepares todavía.",
                    "Pulsa **Empezar a preparar**.",
                    "Usa **Imprimir guía de empaque** y empaca la pieza. Si pidió certificado, "
                    "imprímelo desde el botón **⋯**.",
                    "Cuando lo entregues a la transportadora, escribe la **Transportadora** y el "
                    "**Número de guía**.",
                    "Marca la casilla **Enviar notificación por correo**: viene desmarcada y, "
                    "si la olvidas, la clienta no recibe el aviso.",
                    "Pulsa **Marcar enviado**.",
                    "Cuando la clienta lo reciba, pulsa **Marcar entregado**.",
                ),
                (
                    "Si entregas la pieza en persona y no hay guía, pulsa **⋯**, luego "
                    "**Cambiar estado, cancelar o devolver**: allí el número de guía es opcional.",
                    "Toca el celular de la clienta para escribirle por WhatsApp.",
                ),
                link="admin:orders_order_changelist",
                link_label="Ir a Pedidos",
                image="pedido",
                image_alt="Pedido abierto con el paso para registrar el envío",
                permission=VIEW_ORDERS,
            ),
            Topic(
                "pago-manual",
                "Confirmar una transferencia",
                "Para pedidos que se pagan por fuera de Wompi.",
                (
                    "Revisa en la cuenta del banco que el dinero **sí llegó** y que el valor "
                    "es el correcto. Un pantallazo de la clienta no es suficiente.",
                    "En **Pedidos**, abre el pedido y pulsa **Confirmar pago recibido**.",
                    "Escribe la **Referencia del pago** y sube el **Soporte** en foto o PDF.",
                    "Pulsa **Confirmar pago**. El pedido pasa a Pagado y ya puedes prepararlo.",
                ),
                (
                    "Los pagos con Wompi se confirman solos. No tienes que hacer nada.",
                    "Mientras no se paga, la pieza queda reservada por un tiempo. Después vuelve "
                    "a estar disponible en la tienda.",
                ),
                "Confirmar un pago que no llegó significa entregar una joya sin cobrarla.",
                link="admin:orders_order_changelist",
                link_label="Ir a Pedidos",
                image="pago",
                image_alt="Pedido pendiente con el botón Confirmar pago recibido",
                permission="payments.confirm_manual_payment",
            ),
            Topic(
                "cancelar",
                "Cancelar o recibir una devolución",
                "Qué hacer con el pedido, con el dinero y con la pieza.",
                (
                    "Abre el pedido, pulsa **⋯** y elige **Cambiar estado, cancelar o devolver**.",
                    "Elige **Cancelado** si todavía no se ha enviado, o **Devuelto** si ya "
                    "se envió.",
                    "Escribe el motivo. Para cancelar es obligatorio.",
                    "Marca **Enviar notificación al cliente por correo** si quieres avisarle, y "
                    "pulsa **Sí, cambiar estado**.",
                    "Si ya había pagado, devuelve el dinero **desde el panel de Wompi** o por "
                    "transferencia. El panel de SERTI no devuelve dinero.",
                    "Si cancelaste un pedido pagado, en la misma ficha pulsa **Resolver** en la "
                    "incidencia **Devolución de dinero pendiente** cuando le devuelvas el dinero.",
                    "Para vender de nuevo una pieza **cancelada**, pulsa **Volver a poner a la "
                    "venta** en esa ficha. Mientras tanto queda reservada.",
                ),
                (
                    "Las devoluciones no envían correo. Avísale a la clienta por WhatsApp.",
                    "Una pieza **devuelta** sigue como Vendida. Para ofrecerla otra vez, usa "
                    "**Duplicar** en esa pieza, súbele las fotos y publícala.",
                ),
                "Un pedido cancelado o devuelto no se puede reactivar.",
                link="admin:orders_order_changelist",
                link_label="Ir a Pedidos",
                permission="orders.cancel_order",
            ),
            Topic(
                "mensajes",
                "Responder mensajes",
                "Los que llegan desde la página de Contacto.",
                (
                    "Entra a **Mensajes de contacto** y elige uno de la lista.",
                    "Escribe tu respuesta o empieza con una plantilla, como **Agendar cita**.",
                    "Pulsa **Responder por WhatsApp** o **Responder por correo**. Se abre tu "
                    "aplicación con el texto listo; envíalo desde ahí.",
                    "Vuelve al panel y pulsa **Marcar como respondido**.",
                ),
                ("Usa **Archivar** para guardar los que ya no necesitas o son publicidad.",),
                "El panel no envía la respuesta por ti ni sabe si la enviaste. Por eso hay que "
                "marcarlo.",
                link="admin:inquiries_contactinquiry_changelist",
                link_label="Ir a Mensajes",
                image="mensajes",
                image_alt="Bandeja de mensajes con uno abierto y las plantillas de respuesta",
                permission="inquiries.view_contactinquiry",
            ),
        ),
    ),
    Chapter(
        "Piezas y catálogo",
        "diamond",
        (
            Topic(
                "crear-pieza",
                "Crear una pieza",
                "De la foto a la tienda.",
                (
                    "Entra a **Piezas** y pulsa **Nueva pieza**.",
                    "Escribe el nombre y la descripción corta en español.",
                    "Elige la categoría, las piedras y los materiales.",
                    "Escribe el precio en pesos, sin puntos ni signo.",
                    "Deja vacío el SKU: se crea solo.",
                    "En **Fotos**, agrega las imágenes y elige una **principal**.",
                    "Guarda. Queda como **borrador**: todavía no se ve en la tienda.",
                    "Cuando las fotos terminen de procesarse, usa **Publicar**.",
                ),
                (
                    "Para publicar hacen falta nombre, descripción corta, categoría, precio y "
                    "foto principal. Si falta algo, el panel te dice qué es.",
                    "El inglés es opcional, pero ayuda a vender a visitantes de otros países.",
                    "Si es parecida a otra, usa **Duplicar**: copia los textos, pero no las fotos.",
                ),
                link="admin:catalog_piece_add",
                link_label="Crear una pieza",
                image="piezas",
                image_alt="Lista de piezas en modo vitrina",
                permission="catalog.add_piece",
            ),
            Topic(
                "fotos-pieza",
                "Fotos de una pieza",
                "Las fotos venden la joya: sube al menos dos.",
                (
                    "En **Piezas**, pulsa la joya para abrirla y ve a **Fotos**.",
                    "Elige varias imágenes a la vez y pulsa **Guardar**.",
                    "Marca una como **principal**: es la que se ve primero.",
                    "Si quieres, elige otra para mostrar al pasar el mouse.",
                    "Usa las flechas para cambiar el orden.",
                    "Escribe qué se ve en cada foto. Ayuda a Google y a personas ciegas.",
                ),
                (
                    "Usa luz natural, fondo limpio y la joya en el centro.",
                    "Sirven JPG, PNG, WebP, AVIF y las fotos del iPhone (HEIC), de hasta 25 MB.",
                ),
                "Usa solo fotos propias o con permiso. Nunca imágenes con marca de agua.",
                link="admin:catalog_piece_changelist",
                link_label="Ir a Piezas",
                permission=CATALOG,
            ),
            Topic(
                "precio",
                "Cambiar un precio o poner una oferta",
                "El cambio se ve en la tienda en unos minutos.",
                (
                    "En **Piezas**, pulsa la joya para abrirla.",
                    "Abre **Precio y disponibilidad**.",
                    "Cambia el **Precio (COP)**.",
                    "Para una oferta, deja el precio normal y escribe el nuevo valor en "
                    "**Precio rebajado (COP)**.",
                    "Pulsa **Guardar** y revisa la pieza en la tienda.",
                ),
                (
                    "Para terminar la oferta, borra el precio rebajado y guarda.",
                    "Los pedidos que ya se hicieron conservan el precio con el que se compraron.",
                ),
                "Cuenta los ceros antes de guardar: la tienda cobra exactamente lo que escribas.",
                link="admin:catalog_piece_changelist",
                link_label="Ir a Piezas",
                image="editar-pieza",
                image_alt="Ventana para editar una pieza",
                permission="catalog.change_piece_price",
            ),
            Topic(
                "ocultar",
                "Ocultar, archivar o eliminar",
                "No son lo mismo. Ante la duda, oculta.",
                table=(
                    ("Opción", "Qué pasa", "¿Se puede deshacer?"),
                    ("Ocultar", "Sale de la tienda, pero sigue en el panel.", "Sí, con Publicar"),
                    ("Archivar", "Sale de la tienda para siempre y conserva su historial.", "No"),
                    ("Eliminar", "Se borra del panel. Los pedidos hechos se conservan.", "No"),
                ),
                notes=(
                    "Para ocultar, abre la pieza y apaga el interruptor **En la tienda**. Para "
                    "volver a mostrarla, enciéndelo. Archivar y eliminar están en el botón **⋯**.",
                    "Si vendes una joya por fuera de la página, **ocúltala enseguida** para que "
                    "nadie más la compre.",
                    "Cuando se vende por la página no hagas nada: pasa a **Vendida** sola.",
                ),
                warning="Archivar y eliminar son definitivos. Si crees que la pieza puede volver, "
                "usa Ocultar.",
                link="admin:catalog_piece_changelist",
                link_label="Ir a Piezas",
                permission=COMMERCIAL,
            ),
            Topic(
                "categorias",
                "Categorías y piedras",
                "Los grupos con los que la clienta busca en la tienda.",
                (
                    "Entra a **Categorías** o a **Piedras** y elige una en la lista.",
                    "Cambia el nombre, la descripción o la foto. Abajo ves cómo queda.",
                    "Pulsa **Guardar**.",
                    "Para cambiar el orden, arrastra desde los puntos de la izquierda.",
                    "Para crear otra, pulsa **Nueva**.",
                ),
                (
                    "Con **EN** escribes los textos en inglés.",
                    "No se puede eliminar una categoría que tenga piezas: primero muévelas a otra.",
                ),
                link="admin:catalog_category_changelist",
                link_label="Ir a Categorías",
                image="categorias",
                image_alt="Categorías con la lista a la izquierda y la vista previa",
                permission="catalog.view_category",
            ),
            Topic(
                "colecciones",
                "Colecciones y materiales",
                "Grupos especiales, como Regalos o Novedades.",
                (
                    "Entra a **Colecciones** y elige una arriba.",
                    "Para agregar joyas, búscalas a la derecha y pulsa **+**.",
                    "Para quitar una, pulsa la **×** sobre su foto. La pieza no se borra.",
                    "Arrastra las fotos para cambiar el orden en la tienda.",
                    "Con **Editar nombre, texto y portada** cambias lo demás.",
                ),
                (
                    "La colección **Novedades y Destacados** es la que se ve en el inicio.",
                    "En **Materiales** defines los metales. Se usan en los filtros y en "
                    "**Personaliza tus joyas**.",
                ),
                link="admin:catalog_collection_changelist",
                link_label="Ir a Colecciones",
                image="colecciones",
                image_alt="Colección con sus piezas y el buscador para agregar más",
                permission="catalog.view_collection",
            ),
        ),
    ),
    Chapter(
        "La página web",
        "web",
        (
            Topic(
                "editar-inicio",
                "Cambiar textos y fotos del inicio",
                "Trabajas en un borrador: nadie lo ve hasta que publicas.",
                (
                    "Entra a **Editor visual**. Arriba eliges qué página editar.",
                    "A la izquierda, elige una sección, por ejemplo **Portada**.",
                    "A la derecha, cambia el texto o la foto. En el centro ves cómo queda.",
                    "Cambia **Tamaño** a celular para revisar cómo se ve en el teléfono.",
                    "Cambia a **EN** y revisa también el texto en inglés.",
                    "Cuando todo esté bien, publica. Mira el tema siguiente.",
                ),
                (
                    "El borrador se guarda solo.",
                    "Con las flechas cambias el orden de las secciones. También puedes ocultarlas.",
                    "**Descartar cambios** borra el borrador y vuelve a lo que está publicado.",
                ),
                link="visual-editor",
                link_label="Ir al Editor visual",
                image="editor",
                image_alt="Editor visual con las secciones, la vista previa y los campos",
                permission=WEB,
            ),
            Topic(
                "publicar",
                "Publicar los cambios o volver atrás",
                "Cada publicación queda guardada.",
                (
                    "En el editor, pulsa **Revisar y publicar**.",
                    "Lee la lista de cambios. Si quieres, escribe una nota.",
                    "Pulsa **Publicar ahora**. La tienda se actualiza en unos minutos.",
                    "¿Te equivocaste? Entra a **Historial de publicaciones**.",
                    "Busca la versión que te gustaba y pulsa **Restaurar como borrador**.",
                    "Revísala en el editor y publícala de nuevo.",
                ),
                warning="Restaurar no cambia la tienda por sí solo. Falta publicar.",
                link="cms-history",
                link_label="Ir al Historial",
                permission="cms.publish_content",
            ),
            Topic(
                "tamanos",
                "Tamaños de las fotos",
                "Con estas medidas las fotos se ven nítidas y sin cortes raros.",
                table=(
                    ("Dónde", "Medida", "Forma"),
                    ("Portada del inicio, computador", "2400 × 1350 px", "Horizontal (16:9)"),
                    ("Portada del inicio, celular", "1080 × 1350 px", "Vertical (4:5)"),
                    ("Comprar por categoría", "1600 × 2000 px", "Vertical (4:5)"),
                    ("Fotos de piezas", "1600 × 2000 px", "Vertical (4:5)"),
                    ("Portada de colección", "2400 × 1350 px", "Horizontal (16:9)"),
                    ("Foto para compartir en redes", "1200 × 628 px", "Horizontal"),
                ),
                notes=(
                    "Deja la joya en el centro: en algunos lugares se recortan los bordes.",
                    "En **Biblioteca de fotos** puedes marcar el **punto de interés** para que "
                    "el recorte nunca corte la joya.",
                    "No uses fotos con texto escrito encima: se cruza con los títulos.",
                    "En la portada elige fotos oscuras arriba y a la izquierda, para que se "
                    "lean el menú y el título.",
                ),
                link="cms-media",
                link_label="Ir a la Biblioteca",
                permission=WEB,
            ),
            Topic(
                "paginas",
                "Menús y otras páginas",
                "Personaliza, contacto, envíos y textos legales.",
                (
                    "Entra a **Editor visual** y elige la página arriba, en **Página**.",
                    "Cambia los textos y publica igual que en el inicio.",
                    "En **Menús** cambias los enlaces de arriba y los del final de la página.",
                ),
                (
                    "En **Traducciones pendientes** ves qué textos faltan en inglés.",
                    "**Identidad de marca** cambia los colores y logos de toda la tienda. "
                    "Úsala solo si el cambio está decidido.",
                ),
                "Los términos y la política de privacidad son textos legales. Pide revisión "
                "antes de cambiarlos.",
                link="visual-editor",
                query="document=menu:main",
                link_label="Ir a Menús",
                permission=WEB,
            ),
        ),
    ),
    Chapter(
        "Promociones y ajustes",
        "settings",
        (
            Topic(
                "cupones",
                "Crear un cupón",
                "Un código de descuento para tus clientas.",
                (
                    "Entra a **Cupones** y pulsa el botón **+**.",
                    "Escribe un **Código** corto y fácil, como MAMA10.",
                    "Elige **Porcentaje** o **Fijo** y escribe el valor.",
                    "Pon fecha de inicio y de fin, y un número máximo de usos.",
                    "Si quieres, limítalo a una compra mínima, una categoría o una colección.",
                    "Guarda y pruébalo en el carrito de la tienda antes de anunciarlo.",
                ),
                (
                    "Para detenerlo, quita la marca de **Activo** y guarda.",
                    "Si no marcas **Aplica a piezas en oferta**, no se suma a los precios "
                    "rebajados.",
                ),
                "Un cupón sin fecha de fin ni máximo de usos se puede usar sin límite.",
                link="admin:promotions_coupon_changelist",
                link_label="Ir a Cupones",
                permission="promotions.view_coupon",
            ),
            Topic(
                "datos",
                "Datos del sitio",
                "WhatsApp, correo, redes, pagos y Google.",
                (
                    "Entra a **Datos del sitio** y elige la sección a la izquierda.",
                    "Cambia lo que necesites y pulsa **Guardar cambios**.",
                    "Espera un minuto y revisa la tienda.",
                ),
                (
                    "Si cambias el número de WhatsApp, pulsa **Probar** para confirmar que abre "
                    "el chat correcto.",
                    "Una red social sin enlace no aparece en la tienda.",
                    "En **Pagos y reservas** están las instrucciones para transferencias y el "
                    "tiempo que se guarda una pieza.",
                ),
                link="admin:core_sitesettings_changelist",
                link_label="Ir a Datos del sitio",
                image="datos",
                image_alt="Datos del sitio, sección Contacto y redes",
                permission="core.view_sitesettings",
            ),
            Topic(
                "equipo",
                "Agregar a alguien al equipo",
                "Un usuario por persona, con el permiso justo.",
                (
                    "Entra a **Equipo** y pulsa el botón **+**.",
                    "Escribe su nombre, correo, usuario y una contraseña.",
                    "Elige el **Rol** y guarda.",
                    "Entrégale la contraseña en persona o por llamada, y pídele que la cambie.",
                    "Cuando alguien deje el equipo, abre su usuario y quita la marca de "
                    "**Activo**. No lo elimines.",
                ),
                table=(
                    ("Rol", "Para quién", "Qué puede hacer"),
                    ("Propietario", "Quien administra todo", "Todo, incluido el equipo"),
                    ("Operaciones", "Quien vende y despacha", "Pedidos, piezas, precios y cupones"),
                    (
                        "Contenido",
                        "Quien escribe y sube fotos",
                        "Textos y fotos en borrador; no publica ni cambia precios",
                    ),
                ),
                notes=(
                    "Conviene que haya **dos Propietarios**: si uno pierde el celular, el otro "
                    "le devuelve el acceso.",
                    "En **Auditoría** ves quién hizo cada cambio y cuándo.",
                ),
                link="admin:accounts_user_changelist",
                link_label="Ir a Equipo",
                permission="accounts.view_user",
            ),
        ),
    ),
    Chapter(
        "Cuidado y ayuda",
        "help",
        (
            Topic(
                "cuidado",
                "Lo que no se puede deshacer",
                "Respira y lee dos veces antes de confirmar.",
                table=(
                    ("Acción", "Qué hacer en su lugar"),
                    ("Archivar o eliminar una pieza", "Ocultarla"),
                    ("Cancelar un pedido", "Hablar primero con la clienta"),
                    ("Confirmar un pago sin revisar el banco", "Revisar que el dinero llegó"),
                    ("Eliminar una categoría, piedra o colección", "Ocultarla o renombrarla"),
                ),
                notes=(
                    "Lo que publicas en la página web sí se puede recuperar desde "
                    "**Historial de publicaciones**.",
                ),
                permission=COMMERCIAL,
            ),
            Topic(
                "no-publica",
                "«No puedo publicar una pieza»",
                "Casi siempre falta un dato o la foto se está procesando.",
                (
                    "Abre la pieza y busca el aviso **Para publicar**: dice qué falta.",
                    "Si dice que la foto se está procesando, espera un minuto y recarga.",
                    "Si la foto falló, pulsa **Reintentar** o súbela de nuevo.",
                    "Si la pieza está **Archivada**, no se puede volver a publicar. Usa "
                    "**Duplicar** para crear otra igual y súbele las fotos.",
                ),
                link="admin:catalog_piece_changelist",
                link_label="Ir a Piezas",
                permission=COMMERCIAL,
            ),
            Topic(
                "pago-pendiente",
                "«La clienta pagó y el pedido sigue pendiente»",
                "No la dejes esperando: escríbele y revisa.",
                (
                    "Espera 10 minutos: algunos pagos por PSE tardan en confirmarse.",
                    "Busca el pago en el **panel de Wompi** y mira si está aprobado.",
                    "Si Wompi dice aprobado y el pedido no cambia, avisa a soporte técnico con "
                    "el número del pedido.",
                    "Si Wompi dice rechazado, el banco no hizo el cobro: la clienta puede "
                    "intentar de nuevo.",
                ),
                warning="No le pidas que pague otra vez hasta revisar Wompi.",
                link="admin:orders_order_changelist",
                link_label="Ir a Pedidos",
                permission=VIEW_ORDERS,
            ),
            Topic(
                "perdi-celular",
                "«Perdí el celular o cambié de teléfono»",
                "Sin el código no puedes entrar, pero otra persona puede ayudarte.",
                (
                    "Pide ayuda a otra persona con rol **Propietario**.",
                    "Ella entra a **Equipo** y abre tu usuario.",
                    "En **Verificación en dos pasos**, elimina el dispositivo y guarda.",
                    "Entra de nuevo: verás un código QR para configurar el celular nuevo.",
                ),
                ("Si no hay otro Propietario, hay que pedir ayuda a soporte técnico.",),
            ),
            Topic(
                "no-veo-cambio",
                "«Hice un cambio y no lo veo en la tienda»",
                "Revisa estas tres cosas, en orden.",
                (
                    "¿Guardaste? En el editor visual, además, hay que **publicar**.",
                    "Espera un par de minutos y recarga la página de la tienda.",
                    "Prueba en una ventana privada del navegador, o en otro celular.",
                ),
                ("Si sigue igual, avisa a soporte con una captura de pantalla.",),
            ),
        ),
    ),
)


def rich(text: str) -> SafeString:
    """Escape, then turn **bold** into <strong>."""
    return mark_safe(re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", escape(text)))  # noqa: S308


def guide_chapters(request: HttpRequest) -> list[dict[str, Any]]:
    """Chapters with only the topics this person's role can use."""
    chapters = []
    for chapter in CHAPTERS:
        topics = [
            {
                "slug": topic.slug,
                "title": topic.title,
                "summary": topic.summary,
                "steps": [rich(step) for step in topic.steps],
                "notes": [rich(note) for note in topic.notes],
                "warning": rich(topic.warning) if topic.warning else "",
                "head": topic.table[0] if topic.table else (),
                "rows": topic.table[1:],
                "url": reverse(topic.link) + (f"?{topic.query}" if topic.query else "")
                if topic.link
                else "",
                "link_label": topic.link_label,
                "image": f"core/guide/{topic.image}.webp" if topic.image else "",
                "image_alt": topic.image_alt,
            }
            for topic in chapter.topics
            if not topic.permission or request.user.has_perm(topic.permission)
        ]
        if topics:
            chapters.append({"title": chapter.title, "icon": chapter.icon, "topics": topics})
    return chapters


def guide_page(request: HttpRequest) -> TemplateResponse:
    return TemplateResponse(
        request,
        "admin/core/guide.html",
        {
            **admin.site.each_context(request),
            "title": "Guía de uso",
            "chapters": guide_chapters(request),
            "roles": ", ".join(request.user.groups.values_list("name", flat=True)),
        },
    )
