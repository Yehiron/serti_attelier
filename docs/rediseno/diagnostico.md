# Diagnóstico de la experiencia anterior

Revisado sobre `0218df5`, recorriendo cada pantalla en computador (1440 px) y celular (390 px).

## Qué funcionaba y se conservó

Las reglas de negocio ya eran sólidas: reservas con bloqueo en la base de datos, pagos de Wompi con
firma y sin duplicados, pedidos que guardan su propia copia de la joya, permisos por rol, borradores
y versiones del contenido, y registro de cambios que no se puede alterar. El problema era la forma de llegar a ellas.

## Qué costaba

| # | Problema | Principio afectado | Efecto |
|---|---|---|---|
| 1 | El menú seguía la estructura del sistema, no el trabajo del día | Correspondencia con el mundo real | Había que saber en qué módulo vivía cada tarea |
| 2 | Crear una joya era un formulario largo con pestañas técnicas (SEO, archivo, relaciones) | Carga mental, Ley de Hick | Difícil saber qué faltaba para publicar |
| 3 | El borrador exigía precio y datos completos | Control y libertad | No se podía empezar y seguir luego |
| 4 | Los errores usaban lenguaje del sistema | Ayudar a recuperarse | «Este campo es requerido», sin decir qué hacer |
| 5 | Archivar parecía definitivo; un texto decía que la joya no se podría volver a publicar, y era falso | Visibilidad, confianza | Miedo a tocar |
| 6 | No había forma guiada de registrar una venta en persona | Correspondencia con el trabajo | La joya seguía a la venta en la página |
| 7 | Un encargo a la medida era un mensaje más, sin etapa, cotización ni anticipo | Reconocer antes que recordar | Se llevaba de memoria |
| 8 | Pago y entrega se confundían en un pedido | Visibilidad del estado | Riesgo de enviar sin pago |
| 9 | No había buscador de joyas, pedidos y clientes en un solo lugar | Eficiencia | Entrar módulo por módulo |
| 10 | Letra de 10 a 12 px, botones de menos de 44 px y tablas anchas en el celular | Ley de Fitts, accesibilidad | Toques fallidos |
| 11 | Cada módulo tenía sus propios colores y botones | Consistencia | Se sentía como varios sistemas |

## Decisión de arquitectura

Se rehízo la interfaz sobre el panel existente (Django), sin cambiar de tecnología ni agregar
dependencias. Así se conservan permisos, reglas, registro de cambios e integraciones ya probadas.
