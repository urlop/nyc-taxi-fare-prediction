# Plan: notebook demo v2 (modelo final, mapa e integración de visualizaciones)

Branch: `feature/demo-notebook-v2`, creado desde `feature/route-distance` (commit `7c25113`).

## 1. Alcance

| | |
|---|---|
| **Hacer** | Notebook demo final con el modelo final, el mapa y la comparación con el precio de referencia |
| **Incluye** | Los casos de la tarea CT: los 8 de [demo_cases.md](demo_cases.md) |
| **No incluye** | API ni interfaz web (opcionales) |
| **Listo cuando** | El notebook corre de punta a punta dentro del entorno Docker |

Cubre FR-26 de [requirements.md](requirements.md): cargar el mejor modelo, predecir viajes de ejemplo y mostrar resultados en un mapa de NYC por región.

En este documento, "V2" y "V3" solos son nombres de tareas (notebook v2, mapas). Los modelos se llaman "LightGBM V2" y "LightGBM V3".

## 2. Punto de partida

| Pieza | Dónde está | Estado |
|---|---|---|
| Estimador, casos y precio de referencia | `src/demo/estimator.py`, `src/demo/cases.py`, `app/route_reference.parquet` | En este branch |
| Notebook v1 (5 casos, árbol ajustado, sin mapa) | `notebooks/demo_v1.ipynb` | En este branch |
| Modelo final | `models/boosting/v2/lightgbm_*.joblib` | En este branch |
| Mapas y gráficas por zona (tarea V3) | `src/visualization/nyc_maps.py` | En `origin/feature/nyc-zone-maps`, sin fusionar |
| Entorno Docker base con Jupyter (tarea F2) | `docker/Dockerfile`, `docker-compose.yml` | En `origin/feature/docker-base`, sin fusionar |
| Mapa interactivo de rutas (Leaflet en Streamlit) | `app/map/`, `app/map_demo.py`, `src/demo/map_routes.py`, `compose.demo.yml`; ver [local_map.md](local_map.md) | En este branch (viene de `feature/route-distance`) |
| Guion de la demo | `docs/demo_script.md` | En `origin/docs/demo-script`, sin fusionar |

Las ramas de mapas y de Docker se fusionan sin conflictos con este branch (comprobado con `git merge-tree`).

### Mapa ya implementado en `feature/route-distance`

El notebook lo toma como base y no lo reemplaza.

| Del mapa web | Uso en el notebook v2 |
|---|---|
| Origen en dorado (`#f2ba12`), destino en verde (`#128978`), marcadores A y B | Mismo estilo en `plot_trip_map`, para que las dos demos se vean coherentes |
| Regla de $52 dentro de `map_routes.predict` | Se mueve a `estimator.py`; el mapa web y el notebook usan la misma función |
| Predicción de LightGBM V2 por zonas | Para las mismas zonas y hora, ambos deben dar el mismo valor |
| Búsqueda de direcciones, terminales, islas y ruta por calles | Se quedan en el mapa web |

El notebook no importa `map_routes.py`: ese módulo carga `addresses.py`, que necesita `osmium`, y `osmium` no está en `requirements.txt` (lo instala solo `docker/demo.Dockerfile`).

El mapa web sirve como complemento opcional en vivo, pero no es criterio de aceptación. Necesita OSRM, `data/raw/NewYork.osm.pbf` y los modelos de `models/boosting/v3_measured/`; los dos últimos no están en Git ni en esta copia local.

## 3. Decisiones

1. **Modelo final: LightGBM V2**, como indica [model_comparison.md](model_comparison.md): MAE de test de $1.94 y 3.82 min. LightGBM V3 queda fuera porque se entrena con la distancia medida, que no se conoce antes del viaje, y su demo necesita OSRM.
2. **Entorno: el Docker base de F2**, no `compose.demo.yml`. Ese compose levanta la app web y OSRM, y su imagen no tiene Jupyter ni matplotlib.
3. **Mapa estático (matplotlib)** con las funciones de V3. Se ve en el notebook ejecutado y no necesita servidor. El trayecto se dibuja como línea recta entre centroides, que es la distancia que usa el modelo, con el estilo del mapa web. La ruta por calles se ve en el mapa web.
4. **Tarifa plana JFK ↔ Manhattan: $52 por regla** (FR-09, NFR-09), en ambos sentidos. La estimación del modelo se muestra solo como comparación.
5. **Notebook nuevo** `notebooks/demo_v2.ipynb`; v1 se conserva. Texto en inglés, como el resto del repo, y sin salidas en Git.
6. **La lógica va en `src/`** y el notebook solo la llama.

## 4. Pasos

### Paso 1. Traer el trabajo que falta

- Fusionar `origin/feature/docker-base` y `origin/feature/nyc-zone-maps`.
- Avisar a Lucas, autor de ambas. Si sus PR entran antes a `main`, actualizar desde `main`.
- Correr `pytest`.

### Paso 2. Arreglar el entorno Docker

`docker-compose.yml` no monta `app/`, donde está `route_reference.parquet`. Sin ese archivo `DemoEstimator.from_files()` falla dentro del contenedor.

- Agregar `./app:/app/app:ro` a los servicios `jupyter` y `train`.
- Ampliar `tests/test_docker_config.py` para exigir ese montaje.

### Paso 3. Código compartido

- `src/demo/estimator.py`: constante `FINAL_MODEL = "lightgbm"` y una función para la regla de tarifa plana. `DEFAULT_MODEL` no cambia, para no alterar v1 ni la app.
- `src/demo/map_routes.py`: usar esa función en lugar de su condición propia, sin cambiar el comportamiento.
- `src/visualization/nyc_maps.py`: función `plot_trip_map(zones, trips)` que resalta zona de origen, zona de destino y la línea entre ellas sobre el mapa de NYC.
- Pruebas: la regla en ambos sentidos, un caso que no aplica y el mapa con geometrías sintéticas.

### Paso 4. Notebook `notebooks/demo_v2.ipynb`

| # | Sección | Contenido |
|---:|---|---|
| 1 | Setup | Importar `src`, comprobar archivos requeridos, descargar el parquet de mayo si falta |
| 2 | Modelo final | LightGBM V2, sus 9 entradas y sus MAE y RMSE de test leídos de `metrics.json` |
| 3 | Los 8 casos CT | Tarifa y duración: estimación, referencia, rango, diferencia en $, min y %, número de viajes reales |
| 4 | Mapa de los casos | Los 8 trayectos sobre el mapa |
| 5 | Modelo frente a referencia | Barras por caso, una figura para tarifa y otra para duración |
| 6 | Hora punta frente a noche | Casos 5 y 6: misma ruta, distinta hora |
| 7 | NYC por región | Coropletas, resumen por borough y patrón por hora (funciones de V3) |
| 8 | Tu propio viaje | Origen, destino y hora editables, con tabla y mapa |
| 9 | Límites y mapa interactivo | Centroides, datos de mayo 2022, sin tráfico ni clima, sin propinas ni peajes; enlace a [local_map.md](local_map.md) para ver rutas por calles |

La tarifa estimada lleva su rango según el error típico (FR-11).

### Paso 5. Ejecutar en Docker

Desde la raíz, con Docker Desktop encendido:

```powershell
docker compose build
docker compose run --rm jupyter sh -c "python -m src.data.zone_distances && jupyter nbconvert --to notebook --execute notebooks/demo_v2.ipynb --output-dir data/processed/demo_v2 --ExecutePreprocessor.timeout=600"
docker compose run --rm train
```

La copia ejecutada queda en `data/processed/demo_v2/`, que Git ignora. Sirve de respaldo para la demo en vivo.

Requiere internet la primera vez, para construir la imagen y descargar el shapefile y el parquet de mayo (unos 55 MB).

### Paso 6. Documentar y abrir PR

- `README.md`: sección Demo con el notebook v2 y el comando de Docker.
- `docs/demo_cases.md`: indicar que v2 usa los 8 casos.
- PR con Conventional Commits y 1 revisión, según [CONTRIBUTING.md](../CONTRIBUTING.md).

## 5. Criterios de aceptación

- [ ] El comando del paso 5 termina con código 0 desde un clon limpio, sin archivos copiados a mano.
- [ ] El notebook usa LightGBM V2 y muestra los 8 casos con estimación y referencia.
- [ ] El caso 1 muestra $52 como tarifa plana.
- [ ] Aparecen el mapa de los trayectos y los mapas por zona.
- [ ] Los colores y marcadores del mapa coinciden con los del mapa web.
- [ ] `pytest` pasa en el contenedor.
- [ ] El notebook está en Git sin salidas.
- [ ] No se agregan API ni interfaz web.

## 6. Qué esperar en la demo

Predicciones de LightGBM V2 para los casos CT, obtenidas en `.venv` local (no en Docker):

| Caso | Tarifa modelo / referencia ($) | Duración modelo / referencia (min) |
|---:|---:|---:|
| 1 (JFK, plana) | 57.51 / 52.00 | 65.0 / 52.8 |
| 2 | 29.13 / 30.00 | 23.0 / 30.7 |
| 3 | 32.84 / 35.50 | 24.2 / 32.7 |
| 4 | 10.94 / 9.50 | 15.5 / 12.6 |
| 5 | 14.92 / 13.00 | 22.4 / 18.5 |
| 6 | 10.08 / 13.00 | 10.1 / 18.5 |
| 7 | 6.57 / 5.50 | 8.6 / 6.0 |
| 8 | 31.72 / 29.00 | 34.1 / 23.7 |

La duración se aleja bastante de la referencia en varios casos (el 8, unos 10 min). La referencia es la mediana de todas las horas del mes y el modelo sí usa la hora y el día, así que una diferencia no es necesariamente un error. El notebook debe explicarlo.

## 7. Riesgos y pendientes

| Riesgo o pendiente | Qué hacer |
|---|---|
| El Docker de F2 no se ha probado aquí: el daemon estaba apagado al escribir este plan | Construir la imagen al empezar (paso 2), antes del notebook |
| La imagen instala todo `requirements.txt`, incluido TensorFlow, y la primera construcción tarda | Construirla antes del día de la demo |
| El parquet de mayo completo puede exigir mucha memoria en el contenedor | Leer solo las columnas necesarias; si aun así falla, subir la memoria de Docker Desktop |
| La lista de casos CT aún no tiene la aprobación del equipo | Confirmarla antes de cerrar el PR |
| La demo es el 5 de enero de 2027 | Priorizar pasos 1 a 5; las gráficas por región (sección 7) son lo primero que se puede recortar |
