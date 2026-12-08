# Cómo editar los Aliados y Sponsors (guía rápida)

Todos los comercios y marcas que aparecen en el cintillo infinito (y en el directorio/delivery) se controlan desde un solo archivo: **`assets/data/aliados.json`**.

## Cómo activar un aliado que está en `standby`
1. Sube el logo transparente del negocio (`.webp`, `.png` o `.svg`) a la carpeta **`assets/allies/`**.
2. Abre **`assets/data/aliados.json`** y busca el negocio.
3. Completa estos 3 campos:
   - `"logo": "./assets/allies/nombre-del-logo.webp"`
   - `"enlace": "https://www.instagram.com/usuario_oficial/"` *(o su web oficial)*
   - `"activo": true`
4. Guarda y sube el cambio a GitHub (`git push`). **No hace falta tocar HTML ni CSS.**

## Cómo agregar un aliado nuevo
Copia cualquier bloque `{ ... }` dentro de `"aliados"` en `assets/data/aliados.json`, cámbiale `"id"`, `"nombre"`, `"rubro"`, `"categoria"`, `"ciudad"`, `"logo"`, `"enlace"`, `"descripcion"` y pon `"activo": true`.

## Cómo pausar (dejar en stand by) un aliado
Cambia `"activo": false` (o deja `"logo": ""` o `"enlace": ""`). Automáticamente deja de salir en el cintillo sin perder sus datos.
