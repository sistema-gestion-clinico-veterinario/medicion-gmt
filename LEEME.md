# Medición de SoftVet con la Green Metrics Tool

Escenario para medir con la [Green Metrics Tool](https://www.green-coding.io/products/green-metrics-tool/) el recorrido de inicio de sesión y panel, agenda, historia clínica y reportes del back-end de SoftVet, comparando el código de antes y el de después de las mejoras de Green Software.

## Qué mide

- Versión `antes`: commit `5b27bba` del back-end (`main` antes de las mejoras).
- Versión `despues`: commit `98d2a79` (etiqueta `green-panel-despues`, con las mejoras de reportes, panel e índices).
- Carga fija: 3 usuarios virtuales con 8 iteraciones, el mismo recorrido en cada una, después de un calentamiento de 3 iteraciones.
- Las dos versiones usan los mismos datos de prueba sintéticos (6 clínicas; la mayor con 20 000 citas). Cada base incluye las migraciones de su versión.
- La versión se elige con la variable `VERSION` (`antes` o `despues`), que decide qué imágenes se usan.

La GMT mide la energía de la máquina de referencia donde corre. Es una medición de laboratorio, no de Render ni de Supabase, y no es el consumo de producción.

## Archivos

- `usage_scenario.yml`: escenario que se envía a la GMT (se genera a partir de `usage_scenario.plantilla.yml`).
- `k6/escenario.js`: recorrido de carga.
- `imagenes/`: construcción de las imágenes de Docker (`preparar_imagenes.sh`) y su publicación (`publicar.sh`).

## Pasos

### 1. Construir las imágenes en tu equipo

Necesita Docker Desktop encendido, espacio en disco (unos 4 a 6 GB libres) y dos copias del código a comparar.

```
git -C Veterinaria worktree add --detach ../.wt-gmt-antes 5b27bba
git -C Veterinaria worktree add --detach ../.wt-gmt-despues 98d2a79
ARNES=<carpeta de la rama medicion/energia> ANTES_DIR=<.wt-gmt-antes> DESPUES_DIR=<.wt-gmt-despues> bash gmt-medicion/imagenes/preparar_imagenes.sh
```

El script construye dos imágenes del back-end, levanta un PostgreSQL con los datos de cada versión, y construye dos imágenes de base de datos con los datos ya cargados. Al final genera `usage_scenario.yml` con la clínica de medición.

Para comprobar el escenario en tu Docker antes de publicar (ejecuta los mismos comandos del flujo con una carga reducida y debe terminar con `respuestas_no_200: 0`):

```
python gmt-medicion/imagenes/probar_local.py antes 2
python gmt-medicion/imagenes/probar_local.py despues 2
```

### 2. Publicarlas

```
docker login ghcr.io
bash gmt-medicion/imagenes/publicar.sh
```

Después, en GitHub, poner los paquetes `medicion-backend` y `medicion-db` en visibilidad pública. El servicio gratuito de la GMT no puede descargar imágenes privadas.

### 3. Subir el escenario

Crear un repositorio público (por ejemplo `medicion-gmt`) con el contenido de esta carpeta, sin las carpetas de datos temporales, y con `usage_scenario.yml` en la raíz.

### 4. Pedir las mediciones

En https://metrics.green-coding.io/request.html:

- URL del repositorio: el de `medicion-gmt`.
- Máquina gratuita: `CO2 Profiling - Esprimo P956`.
- Intervalo: `Variance test` (3 mediciones seguidas, gratuito con uso justo).
- Variable `VERSION` con valor `antes`, y luego otra solicitud con `despues`.

El plan gratuito tiene un límite aproximado de 5 ejecuciones al mes y 30 minutos por medición. Dos solicitudes de 3 mediciones pueden superar ese cupo; si pasa, hay que repartirlas entre meses o pedir las repeticiones por separado.

### 5. Comparar

En el panel de la GMT, marcar las ejecuciones de `antes` y `despues` y pulsar «Compare». La diferencia es la variable `VERSION`.

## Lo que no está verificado

- Si el servicio gratuito acepta las imágenes públicas de GHCR y el escenario completo dentro de los 30 minutos.
- Si `k6` y `sleep` están disponibles en la imagen `grafana/k6` como se usan, y si el montaje de `k6/escenario.js` se acepta en el servicio gratuito.
- Si cada paso del flujo (calentamiento y medición) aparece como una fase propia en el informe.
- El arranque del back-end con 1 CPU en la máquina de referencia: el escenario lo espera con un paso del flujo, pero ese arranque ocurre durante la fase de reposo de la GMT y puede variar entre ejecuciones.
