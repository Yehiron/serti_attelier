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
                "Con tu usuario y tu contraseña.",
                (
                    "Abre la dirección del panel que te entregaron y guárdala en favoritos. "
                    "No la publiques ni la compartas.",
                    "Escribe tu usuario y tu contraseña.",
                    "Si pasas 30 minutos sin usar el panel, se cierra solo: vuelve a entrar.",
                    "¿Estabas escribiendo y te dice que la sesión se cerró? No cierres esa página: "
                    "entra de nuevo en otra pestaña, regresa y guarda.",
                ),
                (
                    "El menú está a la izquierda. En el celular está abajo: con **Menú** ves todo.",
                    "Cada persona debe tener su propio usuario. Así queda claro quién hizo "
                    "cada cambio.",
                ),
                "Con tu contraseña se entra a todo el panel. Usa una larga que no tengas en otro "
                "sitio y nunca la compartas, aunque te digan que es soporte.",
            ),
            Topic(
                "cada-dia",
                "Tu rutina de cada día",
                "Cinco minutos en la mañana y otros cinco en la tarde.",
                (
                    "Entra a **Inicio** y mira **Necesita tu atención**: ahí está lo "
                    "pendiente, con un botón para resolverlo.",
                    "En **Pedidos**, revisa **Por preparar**. Las transferencias por "
                    "confirmar salen en Inicio.",
                    "Responde los **Mensajes** y las **Personalizaciones** nuevas.",
                    "Mira la campana de arriba a la derecha: avisa cuando llega un pedido.",
                    "Entra a la tienda con **Ver mi tienda** y confirma que todo se vea bien.",
                ),
                link="admin:index",
                link_label="Ir a Inicio",
                image="inicio",
                image_alt="Pantalla de inicio con lo que necesita atención y los accesos rápidos",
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
                "Desde que se aprueba el pago hasta que el cliente lo recibe.",
                (
                    "Entra a **Pedidos** y toca uno. Arriba verás el **Siguiente paso**.",
                    "Comprueba que diga **Pagado**. Si no, no lo prepares todavía.",
                    "Pulsa **Empezar a preparar**.",
                    "Usa **Imprimir guía de empaque** y empaca la joya. Si pidió certificado, "
                    "imprímelo desde **Más opciones**.",
                    "Cuando lo entregues a la transportadora, escribe la **Transportadora** y el "
                    "**Número de guía**.",
                    "Marca **Avisarle por correo**: si la olvidas, el cliente no recibe el aviso.",
                    "Pulsa **Marcar enviado**.",
                    "Cuando el cliente lo reciba, pulsa **Marcar entregado**.",
                ),
                (
                    "Si entregas la joya en persona y no hay guía, abre "
                    "**Más opciones** y usa **Cambiar estado**: allí la guía es opcional.",
                    "Toca el celular del cliente para escribirle por WhatsApp.",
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
                    "es el correcto. Un pantallazo del cliente no es suficiente.",
                    "En **Pedidos**, abre el pedido y pulsa **Confirmar pago recibido**.",
                    "Escribe la **Referencia del pago** y sube el **Soporte** en foto o PDF.",
                    "Pulsa **Confirmar pago**. El pedido pasa a Pagado y ya puedes prepararlo.",
                ),
                (
                    "Los pagos con Wompi se confirman solos. No tienes que hacer nada.",
                    "Mientras no se paga, la joya queda reservada por un tiempo. Después vuelve "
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
                "Qué hacer con el pedido, con el dinero y con la joya.",
                (
                    "Abre el pedido y entra a **Más opciones**.",
                    "Usa **Cancelar pedido** si no se ha enviado, o **Registrar devolución** "
                    "si ya se envió.",
                    "Escribe el motivo. Para cancelar es obligatorio.",
                    "Marca **Avisarle por correo** si quieres que se entere, y confirma.",
                    "Si ya había pagado, devuelve el dinero **desde el panel de Wompi** o por "
                    "transferencia. El panel de SERTI no devuelve dinero.",
                    "Si cancelaste un pedido pagado, el pedido queda en **Por revisar** "
                    "hasta que anotes cómo devolviste el dinero con **Marcar como resuelto**.",
                    "Para vender de nuevo una joya **cancelada**, pulsa **Volver a poner a la "
                    "venta** en esa ficha. Mientras tanto queda reservada.",
                ),
                (
                    "Las devoluciones no envían correo. Avísale al cliente por WhatsApp.",
                    "Una joya **devuelta** sigue como Vendida. Para ofrecerla otra vez, usa "
                    "**Duplicar** en esa joya, súbele las fotos y publícala.",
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
                    "Entra a **Mensajes** y toca uno de la lista.",
                    "Escribe tu respuesta o empieza con una lista, como **Agendar cita**.",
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
                image_alt="Bandeja de mensajes con uno abierto y las respuestas listas",
                permission="inquiries.view_contactinquiry",
            ),
            Topic(
                "personalizaciones",
                "Seguir una personalización",
                "Personas que quieren una joya hecha a su medida.",
                (
                    "Entra a **Personalizaciones** y toca una solicitud.",
                    "Escríbele por WhatsApp o por correo desde ahí mismo.",
                    "En **Seguimiento**, elige en qué va: por ejemplo, cotizada o en el taller.",
                    "Anota lo que te dijo: talla, piedra, ideas y presupuesto.",
                    "Escribe el **valor que le cotizaste**, el **anticipo** y la "
                    "**fecha prometida**.",
                    "Pulsa **Guardar seguimiento**.",
                ),
                (
                    "Las notas y los valores solo los ve tu equipo.",
                    "Si te manda fotos de referencia, guárdalas en el chat: el panel todavía no "
                    "las recibe.",
                ),
                "El anticipo queda solo anotado: el panel no lo cobra.",
                link="admin:inquiries_contactinquiry_changelist",
                query="bandeja=custom",
                link_label="Ir a Personalizaciones",
                permission="inquiries.view_contactinquiry",
            ),
        ),
    ),
    Chapter(
        "Tus joyas",
        "diamond",
        (
            Topic(
                "crear-pieza",
                "Agregar una joya",
                "Cuatro pasos cortos. Puedes parar y seguir después.",
                (
                    "Toca **Agregar joya** en Inicio o en **Mis joyas**.",
                    "**Fotografías:** elige todas las que tenga la joya. La primera es la portada.",
                    "**Información general:** el nombre, la categoría y una descripción corta.",
                    "**Características:** la piedra, el metal y las medidas que sepas. Lo que "
                    "dejes vacío no se muestra.",
                    "**Precio y publicación:** escribe el precio en pesos; los puntos se "
                    "ponen solos. También ves cómo quedará.",
                    "Pulsa **Publicar en mi tienda**, o **Guardar para después** si te falta algo.",
                ),
                (
                    "Lo que guardas para después queda en **Borradores**: nadie lo ve en la "
                    "tienda.",
                    "Lo que hace falta para publicar está marcado como **Necesario para "
                    "publicar**.",
                    "El código de referencia se crea solo.",
                    "Si es parecida a otra, abre esa joya y usa **Más opciones**, **Duplicar**: "
                    "copia los textos, pero no las fotos.",
                ),
                link="admin:catalog_piece_add",
                link_label="Agregar una joya",
                image="piezas",
                image_alt="Agregar una joya, paso de fotografías",
                permission="catalog.add_piece",
            ),
            Topic(
                "fotos-pieza",
                "Cambiar las fotos de una joya",
                "Las fotos venden la joya: sube al menos dos.",
                (
                    "En **Mis joyas**, busca la joya y toca **Cambiar fotos**.",
                    "Pulsa **Elegir fotografías** y escoge varias a la vez.",
                    "Para cambiar la portada o el orden, usa las opciones de cada foto o "
                    "arrástrala.",
                    "Describe qué se ve en cada foto. Ayuda a Google y a personas ciegas.",
                    "Pulsa **Guardar cambios**.",
                ),
                (
                    "Usa luz natural, fondo liso y la joya en el centro.",
                    "Sirven JPG, PNG, WebP, AVIF y las fotos del iPhone (HEIC), de hasta 25 MB.",
                ),
                "Usa solo fotos propias o con permiso. Nunca imágenes con marca de agua.",
                link="admin:catalog_piece_changelist",
                link_label="Ir a Mis joyas",
                permission=CATALOG,
            ),
            Topic(
                "precio",
                "Cambiar un precio o poner una promoción",
                "Sin abrir la joya, desde la lista.",
                (
                    "En **Mis joyas**, busca la joya por su nombre.",
                    "Toca **Cambiar precio** y escribe el valor nuevo.",
                    "Para una promoción, deja el precio normal y escribe el rebajado en "
                    "**Precio en promoción**.",
                    "Pulsa **Guardar precio** y revisa la joya en la tienda.",
                ),
                (
                    "Para terminar la promoción, borra el precio en promoción y guarda.",
                    "Los pedidos que ya se hicieron conservan el precio con el que se compraron.",
                ),
                "Cuenta los ceros antes de guardar: la tienda cobra exactamente lo que escribas.",
                link="admin:catalog_piece_changelist",
                link_label="Ir a Mis joyas",
                image="editar-pieza",
                image_alt="Ventana para cambiar el precio de una joya",
                permission="catalog.change_piece_price",
            ),
            Topic(
                "venta-fisica",
                "Vendí una joya en persona",
                "Márcala enseguida para que nadie más la compre en la página.",
                (
                    "En **Mis joyas**, busca la joya.",
                    "Toca **La vendí**.",
                    "Si quieres, escribe una nota, por ejemplo «Feria de diciembre».",
                    "Pulsa **Sí, ya la vendí**.",
                ),
                (
                    "La joya queda como **Vendida** y ya no se puede comprar en la tienda.",
                    "Si te equivocaste, abre la joya y pulsa **Deshacer la venta física**.",
                    "Cuando se vende por la página no hagas nada: pasa a **Vendida** sola.",
                ),
                "No crea un pedido ni suma en Informes: solo cambia la disponibilidad.",
                link="admin:catalog_piece_changelist",
                link_label="Ir a Mis joyas",
                permission=COMMERCIAL,
            ),
            Topic(
                "ocultar",
                "Ocultar, archivar o eliminar",
                "No son lo mismo. Ante la duda, oculta.",
                table=(
                    ("Opción", "Qué pasa", "¿Se puede deshacer?"),
                    ("Ocultar", "Sale de la tienda, pero sigue en tu lista.", "Sí, con Publicar"),
                    (
                        "Archivar",
                        "Sale de la tienda y de tu lista. Queda en «Archivadas».",
                        "Sí, con Recuperar",
                    ),
                    ("Eliminar", "Se borra del panel. Los pedidos hechos se conservan.", "No"),
                ),
                notes=(
                    "Las tres están al abrir la joya, en **Más opciones**.",
                    "Una joya recuperada vuelve como borrador, con sus fotos y datos.",
                ),
                warning="Eliminar es definitivo. Si crees que la joya puede volver, archívala.",
                link="admin:catalog_piece_changelist",
                link_label="Ir a Mis joyas",
                permission=COMMERCIAL,
            ),
            Topic(
                "categorias",
                "Categorías y piedras",
                "Los grupos con los que el cliente busca en la tienda.",
                (
                    "Entra a **Categorías** o a **Piedras** y elige una en la lista.",
                    "Cambia el nombre, la descripción o la foto. Abajo ves cómo queda.",
                    "Pulsa **Guardar cambios**.",
                    "Para cambiar el orden, arrastra o usa las flechas de la lista.",
                    "Para crear otra, pulsa **Agregar categoría** o **Agregar piedra**.",
                ),
                (
                    "Con **Inglés** escribes los textos en ese idioma.",
                    "Con **Mostrar en la tienda** apagado, los clientes no la ven.",
                    "No se puede eliminar una categoría que tenga joyas: primero muévelas a otra.",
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
                    "Para agregar joyas, búscalas a la derecha y pulsa **Agregar**.",
                    "Para quitar una, pulsa la **×** sobre su foto. La joya no se borra.",
                    "Para cambiar el orden, arrastra las fotos o usa sus flechas.",
                    "Pulsa **Guardar colección**.",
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
                image_alt="Colección con sus joyas y el buscador para agregar más",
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
                    "Entra a **Textos y fotos**. Arriba eliges qué página editar.",
                    "A la izquierda, elige una parte de la página, por ejemplo la portada.",
                    "A la derecha, cambia el texto o la foto. En el centro ves cómo queda.",
                    "Elige **Celular** para revisar cómo se ve en el teléfono.",
                    "Elige **Inglés** y revisa también ese texto.",
                    "Cuando todo esté bien, publica. Mira el tema siguiente.",
                ),
                (
                    "El borrador se guarda solo.",
                    "Con las flechas cambias el orden de las partes. También puedes ocultarlas.",
                    "**Descartar cambios** borra el borrador y vuelve a lo que está publicado.",
                ),
                link="visual-editor",
                link_label="Ir a Textos y fotos",
                image="editor",
                image_alt="Textos y fotos con las secciones, la vista previa y los campos",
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
                    "¿Te equivocaste? Entra a **Versiones anteriores**.",
                    "Busca la versión que te gustaba y pulsa **Restaurar como borrador**.",
                    "Revísala en el editor y publícala de nuevo.",
                ),
                warning="Restaurar no cambia la tienda por sí solo. Falta publicar.",
                link="cms-history",
                link_label="Ir a Versiones anteriores",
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
                    ("Fotos de joyas", "1600 × 2000 px", "Vertical (4:5)"),
                    ("Portada de colección", "2400 × 1350 px", "Horizontal (16:9)"),
                    ("Foto para compartir en redes", "1200 × 628 px", "Horizontal"),
                ),
                notes=(
                    "Deja la joya en el centro: en algunos lugares se recortan los bordes.",
                    "En **Mis fotografías** puedes marcar **lo más importante de la foto** para "
                    "que el recorte nunca corte la joya.",
                    "No uses fotos con texto escrito encima: se cruza con los títulos.",
                    "En la portada elige fotos oscuras arriba y a la izquierda, para que se "
                    "lean el menú y el título.",
                ),
                link="cms-media",
                link_label="Ir a Mis fotografías",
                permission=WEB,
            ),
            Topic(
                "paginas",
                "Menús y otras páginas",
                "Personaliza, contacto, envíos y textos legales.",
                (
                    "Entra a **Textos y fotos** y elige la página arriba, en "
                    "**¿Qué quieres cambiar?**",
                    "Cambia los textos y publica igual que en el inicio.",
                    "En **Menús de la página** cambias los enlaces de arriba y los del final.",
                ),
                (
                    "En **Textos por traducir** ves qué textos faltan en inglés.",
                    "**Logo y colores** cambia los colores y logos de toda la tienda. "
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
                "Un código de descuento para tus clientes.",
                (
                    "Entra a **Cupones** y pulsa **Crear un cupón**.",
                    "Escribe un **Código** corto y fácil, como MAMA10.",
                    "Elige porcentaje o valor fijo, y escribe cuánto descuenta.",
                    "Escribe cuándo empieza, cuándo termina y cuántas veces se puede usar.",
                    "En **Más condiciones** puedes pedir una compra mínima, una categoría o "
                    "una colección.",
                    "Pulsa **Crear cupón** y pruébalo en el carrito antes de anunciarlo.",
                ),
                (
                    "Para detenerlo, quita la marca de **Cupón encendido** y guarda.",
                    "Si no marcas **También sirve para joyas en promoción**, no se suma a "
                    "los precios rebajados.",
                ),
                "Un cupón sin fecha de fin ni máximo de usos se puede usar sin límite.",
                link="admin:promotions_coupon_changelist",
                link_label="Ir a Cupones",
                permission="promotions.view_coupon",
            ),
            Topic(
                "datos",
                "Datos de la tienda",
                "WhatsApp, correo, redes, pagos y Google.",
                (
                    "Entra a **Datos de la tienda** y elige la sección a la izquierda.",
                    "Cambia lo que necesites y pulsa **Guardar cambios**.",
                    "Espera un minuto y revisa la tienda.",
                ),
                (
                    "Si cambias el número de WhatsApp, pulsa **Probar** para confirmar que abre "
                    "el chat correcto.",
                    "Una red social sin enlace no aparece en la tienda.",
                    "En **Pagos y reservas** están las instrucciones para transferencias y el "
                    "tiempo que se guarda una joya.",
                ),
                link="admin:core_sitesettings_changelist",
                link_label="Ir a Datos de la tienda",
                image="datos",
                image_alt="Datos de la tienda, sección Contacto y redes",
                permission="core.view_sitesettings",
            ),
            Topic(
                "equipo",
                "Agregar a alguien al equipo",
                "Un usuario por persona, con el permiso justo.",
                (
                    "Entra a **Personas con acceso** y pulsa **Agregar persona**.",
                    "Escribe su nombre, correo, usuario y una contraseña.",
                    "Elige el **Rol** y guarda.",
                    "Entrégale la contraseña en persona o por llamada, y pídele que la cambie.",
                    "Cuando alguien deje el equipo, abre su usuario y quita la marca de "
                    "**Puede entrar al panel**. No lo elimines.",
                ),
                table=(
                    ("Rol", "Para quién", "Qué puede hacer"),
                    ("Propietario", "Quien administra todo", "Todo, incluido el equipo"),
                    ("Operaciones", "Quien vende y despacha", "Pedidos, joyas, precios y cupones"),
                    (
                        "Contenido",
                        "Quien escribe y sube fotos",
                        "Textos y fotos en borrador; no publica ni cambia precios",
                    ),
                ),
                notes=(
                    "Conviene que haya **dos Propietarios**: si uno pierde el acceso, el otro "
                    "se lo devuelve.",
                    "En **Quién cambió qué** ves quién hizo cada cambio y cuándo.",
                ),
                link="admin:accounts_user_changelist",
                link_label="Ir a Personas con acceso",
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
                    ("Eliminar una joya", "Ocultarla o archivarla"),
                    ("Cancelar un pedido", "Hablar primero con el cliente"),
                    ("Confirmar un pago sin revisar el banco", "Revisar que el dinero llegó"),
                    ("Eliminar una categoría, piedra o colección", "Ocultarla o renombrarla"),
                ),
                notes=(
                    "Lo que publicas en la página web sí se puede recuperar desde "
                    "**Versiones anteriores**.",
                ),
                permission=COMMERCIAL,
            ),
            Topic(
                "no-publica",
                "«No puedo publicar una joya»",
                "Casi siempre falta un dato o la foto se está procesando.",
                (
                    "Abre la joya y ve a **Precio y publicación**: ahí dice qué falta.",
                    "Si dice que la foto se está procesando, espera un minuto y recarga.",
                    "Si la foto falló, pulsa **Reintentar** o súbela de nuevo.",
                    "Si está archivada, entra a **Más opciones**, **Recuperar**, y publícala.",
                ),
                link="admin:catalog_piece_changelist",
                link_label="Ir a Mis joyas",
                permission=COMMERCIAL,
            ),
            Topic(
                "pago-pendiente",
                "«El cliente pagó y el pedido sigue pendiente»",
                "No lo dejes esperando: escríbele y revisa.",
                (
                    "Espera 10 minutos: algunos pagos por PSE tardan en confirmarse.",
                    "Busca el pago en el **panel de Wompi** y mira si está aprobado.",
                    "Si Wompi dice aprobado y el pedido no cambia, avisa a soporte técnico con "
                    "el número del pedido.",
                    "Si Wompi dice rechazado, el banco no hizo el cobro: el cliente puede "
                    "intentar de nuevo.",
                ),
                warning="No le pidas que pague otra vez hasta revisar Wompi.",
                link="admin:orders_order_changelist",
                link_label="Ir a Pedidos",
                permission=VIEW_ORDERS,
            ),
            Topic(
                "olvide-contrasena",
                "«Olvidé mi contraseña»",
                "Puedes crear una nueva sin ayuda.",
                (
                    "En la pantalla de entrada, toca **¿Olvidaste tu contraseña?**",
                    "Escribe el correo de tu cuenta.",
                    "Abre el enlace que te llega y crea la contraseña nueva.",
                ),
                (
                    "Si no llega, revisa la carpeta de correo no deseado.",
                    "Después de 5 intentos fallidos, el acceso se pausa 30 minutos.",
                ),
            ),
            Topic(
                "no-veo-cambio",
                "«Hice un cambio y no lo veo en la tienda»",
                "Revisa estas tres cosas, en orden.",
                (
                    "¿Guardaste? En **Mi página web**, además, hay que **publicar**.",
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


# The question each screen answers at its foot. Keys are URL names without the "admin:" prefix.
SCREEN_TOPICS = {
    "index": "cada-dia",
    "catalog_piece_changelist": "precio",
    "catalog_piece_add": "crear-pieza",
    "catalog_piece_change": "crear-pieza",
    "catalog_piece_delete": "ocultar",
    "catalog_category_changelist": "categorias",
    "catalog_stone_changelist": "categorias",
    "catalog_material_changelist": "categorias",
    "catalog_collection_changelist": "colecciones",
    "orders_order_changelist": "preparar-enviar",
    "orders_order_change": "preparar-enviar",
    "inquiries_contactinquiry_changelist": "mensajes",
    "panel-inventory": "venta-fisica",
    "cms-media": "tamanos",
    "cms-history": "publicar",
    "cms-review-publish": "publicar",
    "cms_page_changelist": "paginas",
    "promotions_coupon_changelist": "cupones",
    "promotions_coupon_add": "cupones",
    "promotions_coupon_change": "cupones",
    "core_sitesettings_change": "datos",
    "accounts_user_changelist": "equipo",
    "accounts_user_add": "equipo",
    "accounts_user_change": "equipo",
}


def screen_topic(request: HttpRequest) -> dict[str, str] | None:
    """The help topic for this screen, if this person's role can open it."""
    match = request.resolver_match
    slug = SCREEN_TOPICS.get(match.url_name or "") if match else None
    if slug == "mensajes" and request.GET.get("bandeja") == "custom":
        slug = "personalizaciones"
    for chapter in CHAPTERS:
        for topic in chapter.topics:
            if topic.slug == slug and (
                not topic.permission or request.user.has_perm(topic.permission)
            ):
                return {"title": topic.title, "url": f"{reverse('admin-guide')}#{slug}"}
    return None


def guide_page(request: HttpRequest) -> TemplateResponse:
    return TemplateResponse(
        request,
        "admin/core/guide.html",
        {
            **admin.site.each_context(request),
            "title": "Ayuda",
            "chapters": guide_chapters(request),
            "roles": ", ".join(request.user.groups.values_list("name", flat=True)),
        },
    )
