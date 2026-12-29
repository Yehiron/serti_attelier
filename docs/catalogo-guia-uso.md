# Catálogo: guía de uso

> La guía para quien administra la tienda está en el panel: **Guía de uso**
> (`backend/apps/core/guide.py`). Este documento conserva el detalle técnico del catálogo.

## Crear una pieza

1. Entra a **Catálogo → Piezas → Nueva pieza**.
2. Escribe el nombre y una descripción corta en español, elige la categoría y
   completa el precio en pesos colombianos. Agrega piedras, materiales y medidas
   cuando correspondan. El inglés es opcional y tiene su sección plegada.
3. Deja vacío el SKU para generarlo al guardar. Por ejemplo, una pieza de Anillos
   recibe `SRT-ANI-0001`; una subcategoría usa el prefijo de su categoría principal.
   Si aún no eliges categoría, usa `SRT-GEN-0001`. También puedes escribir un SKU
   propio que no esté usado. Cambiar de categoría después no cambia el SKU.
4. Guarda como borrador para continuar después. El borrador no aparece en la tienda.

## Fotos y publicación

- Selecciona varias fotos en **Nuevas fotos** y guarda. Mientras se procesan,
  verás **Procesando**; al terminar aparecerán listas. Si falla una, usa
  **Reintentar**; si sigue fallando, reemplázala o pide ayuda.
- Elige una sola **principal**: es la que presenta la pieza en la tienda.
  Elige otra para el efecto al pasar el mouse, si lo quieres. Puedes usar
  **Quitar efecto al pasar el mouse** para dejarlo sin ese efecto.
- Usa las flechas para ordenar la galería y **Reemplazar foto** para cambiar un
  archivo. Los cambios se aplican al guardar. Describe cada foto en español para
  accesibilidad y Google; el inglés es opcional.
- Revisa **Lista para publicar**. Debe tener nombre, descripción corta, categoría,
  precio y foto principal lista. Después usa **Guardar y publicar** o **Publicar**.
  Si la foto aún se procesa, el sistema guarda el borrador y te avisa: tendrás que
  publicar cuando esté lista; no se publica sola.
- En una pieza publicada puedes agregar fotos secundarias o cambiar la principal
  por otra ya lista. Para reemplazar el archivo principal, primero oculta la pieza
  o elige otra principal lista. No puedes borrar la última foto de una publicada.

## Ocultar, archivar o duplicar

- **Ocultar del catálogo** retira la pieza de la tienda. Podrás volver a publicarla
  cuando cumpla la lista de requisitos.
- **Archivar es definitivo**: retira la pieza y no permite volver a publicarla,
  ni siquiera al Propietario. Revisa bien la confirmación.
- **Duplicar** crea otra pieza como borrador disponible y abre su ficha. Copia
  textos, atributos, piedras, materiales y colecciones; no copia fotos ni piezas
  relacionadas. Su SKU será como `REFERENCIA-COPIA-1`, con el siguiente número
  libre; las referencias largas se acortan para que quepa el sufijo. Agrega sus
  propias fotos antes de publicarla.
- El borrado se limita a borradores sin pedidos, reservas ni historial de inventario,
  que tampoco estén vendidos o reservados. Para retirar una pieza con historial,
  usa ocultar o archivar según corresponda.

## Categorías y portadas

Desde la ficha pulsa **Nueva categoría**, escribe el nombre y deja vacía la
categoría superior para crear una principal. Para una subcategoría, elige una
principal activa. Solo hay un nivel de subcategorías. Un nombre no puede repetirse
bajo el mismo padre. Al crearla queda seleccionada sin perder los demás campos;
recuerda guardar la pieza. Sin JavaScript, el acceso abre la creación en otra
pestaña: guarda allí y vuelve a la pieza para actualizar el selector.

Puedes cambiar portadas desde la categoría, piedra o colección y desde el editor
visual. **Categorías y piedras conservan la proporción de la foto; las colecciones
se recortan a 16:9**. Algunas tarjetas de la tienda recortan lo visible para llenar
su espacio: centra el motivo de la foto y revisa la presentación.

## Qué puede hacer cada rol

| En el catálogo | Propietario | Operaciones | Contenido |
|---|---|---|---|
| Editar textos, clasificación, medidas y fotos | Sí | Sí | Sí |
| Ver precios | Sí | Sí | Sí, solo lectura |
| Cambiar precios, crear o duplicar piezas | Sí | Sí | No |
| Publicar, ocultar, archivar o marcar preventa | Sí | Sí | No |
| Borrar fotos o borradores que permitan borrado | Sí | Sí | No |
| Crear/editar categorías, piedras, materiales, colecciones y portadas | Sí | Sí | Sí |
| Borrar clasificaciones si no están protegidas por relaciones | Sí | Sí | No |
| Consultar Historial de la pieza o clasificación | Sí | Sí | Sí |

La Propietaria también administra usuarios y roles. En Ajustes → Auditoría puede consultar la auditoría general en modo de solo lectura, buscar registros y filtrarlos por acción, fecha o responsable.
Contenido puede editar contenido de la página web, pero no publicarlo; tampoco puede
publicar piezas. Operaciones puede consultar ese contenido, sin editarlo.

## Historial

El botón superior **Historial** muestra quién cambió la pieza, cuándo y qué cambió,
con nombres de piedras, materiales, colecciones y fotos. También está disponible en
las clasificaciones: allí aparecen sus cambios de portada, incluso los hechos desde
el editor visual. Los cambios anteriores al registro nuevo pueden mostrar referencias
numéricas. Si una acción da error y no se guarda, sus cambios tampoco quedan grabados.
