# Despliegue y vuelta atrás

**Pendiente de autorización.** Nada de esta rama está en `sertiattelier.com`.

## Cambios en la base de datos

Las tres migraciones agregan o amplían; ninguna borra información.

| Migración | Qué hace | Cómo se revierte |
|---|---|---|
| `catalog 0016` | Un borrador o una joya archivada puede no tener precio. Una joya publicada sigue exigiéndolo, ahora también en la base de datos | `migrate catalog 0015`. Falla si queda algún borrador sin precio: ponle precio o elimínalo antes |
| `inquiries 0002` | Crea la tabla de encargos (etapa, cotización, anticipo, fecha) | `migrate inquiries 0001`. **Borra los encargos anotados**: hay que copiarlos antes |
| `inventory 0008` | Agrega los motivos «Venta física» y «Venta física deshecha» | `migrate inventory 0007`. No toca datos |

## Antes

1. Confirmar que no hay ediciones a medias en «Mi página web».
2. Comprobar que ninguna joya publicada u oculta está sin precio (la versión en vivo ya lo impedía).
3. La copia de seguridad la hace el mismo script antes de migrar.

## Desplegar

En el servidor, con la rama ya unida a `main`:

```bash
infra/scripts/deploy.sh
```

El script trae `main`, construye, copia la base de datos, migra, reinicia y espera a que responda.

Esta versión también cambia `infra/Caddyfile` (retira un permiso de ventana incrustada que ya no se
usa). Caddy solo lo lee al reiniciar:

```bash
docker compose -f infra/docker-compose.yml --env-file .env.production restart caddy
```

## Comprobar después

- Entrar al panel; abrir Inicio, Mis joyas, Pedidos y Mi página web.
- Abrir la tienda en español y en inglés, y una joya.
- Crear un borrador de joya y eliminarlo.
- No hacer compras: los pagos en vivo son reales.

## Volver atrás

La versión anterior es `0218df5`. Su código funciona con las tres migraciones puestas mientras no
haya borradores sin precio, así que **no hace falta revertir la base de datos**:

```bash
git checkout 0218df5 && infra/scripts/deploy.sh --no-pull
```

Los encargos anotados quedan guardados y vuelven a verse al instalar otra vez el panel nuevo.
Restaurar la copia de seguridad es el último recurso: se perderían los pedidos posteriores a ella.
