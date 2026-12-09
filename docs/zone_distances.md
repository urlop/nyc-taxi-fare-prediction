# Distancias entre zonas

Se generaron **263 centroides y 69.169 pares dirigidos (263 × 263)** desde el
[shapefile oficial de TLC](https://d37ci6vzurychx.cloudfront.net/misc/taxi_zones.zip),
disponible en la [página de datos TLC](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page).
No se usan viajes ni targets para calcular estas distancias.

## Generar y validar

Desde la raíz, con el entorno Python 3.10 del proyecto activado:

```bash
python -m pip install -r requirements.txt -r requirements-geo.txt
python -m src.data.zone_distances
python -m pytest
```

El script descarga `data/raw/taxi_zones.zip` si falta y genera:

| Archivo | Columnas |
|---|---|
| `data/processed/zone_centroids.csv` | `locationid`, `latitude`, `longitude` (WGS84, grados) |
| `data/processed/zone_distances.csv` | `pulocationid`, `dolocationid`, `haversine_km` (kilómetros) |

Los datos quedan locales e ignorados por Git, según las reglas del proyecto;
se versionan el generador y su documentación. Los tests geográficos se omiten
si no se instaló la dependencia opcional `requirements-geo.txt`.

## Método y límites

1. Agrupar geometrías por `LocationID` (no por `OBJECTID`).
2. Calcular el centroide geométrico en EPSG:2263, el sistema proyectado local;
   después transformar el punto a WGS84/EPSG:4326.
3. Aplicar haversine con radio terrestre medio de 6.371,0088 km a cada par.
   La tabla incluye ida, vuelta y pares de una zona consigo misma.

Solo se incluyen IDs **1–263**. Los códigos **264 y 265** no tienen geometría
en el shapefile: no se les inventa centroide ni distancia. En la futura unión
con viajes deberán detectarse y excluirse o recibir una política explícita
en D5; no convertir esos casos a cero.

La diagonal vale cero: dos puntos con el mismo centroide tienen distancia
cero, aunque un viaje dentro de esa zona sí recorra kilómetros. Los centroides
de zonas irregulares pueden caer fuera del polígono. Esta es una distancia
geográfica aproximada, no distancia por calles ni longitud del viaje real.
Su unión como entrada del modelo queda para D5. `trip_distance` está en millas;
esta tabla usa kilómetros y no debe reemplazarse sin considerar la unidad.

## Validación realizada (2026-12-09)

El script volvió a cargar el CSV y verificó: 69.169 pares únicos, cobertura
completa 1–263, sin vacíos ni valores no finitos, distancias no negativas,
simetría y diagonal cero. Los cinco pares pasan intervalos geográficos amplios
de control; estos intervalos no son mediciones por carretera.

| Par (IDs) | Distancia entre centroides | Intervalo de control |
|---|---:|---:|
| JFK – Times Sq/Theatre District (132–230) | 20,858 km | 15–30 km |
| LaGuardia – Times Sq/Theatre District (138–230) | 9,451 km | 7–15 km |
| Newark – Times Sq/Theatre District (1–230) | 17,691 km | 15–30 km |
| JFK – LaGuardia (132–138) | 15,955 km | 12–22 km |
| Times Sq/Theatre District – Midtown Center (230–161) | 0,582 km | 0,2–2 km |

SHA256 del ZIP utilizado:
`f6d711917bb4340f8f644d5366c51665489eb2d426dd1a4a55677721ae5adf17`.
El script imprime este hash para detectar cambios de la fuente al regenerar.

Validación repetida con **Python 3.10.22**, las versiones fijadas de
`requirements.txt` y GeoPandas 1.1.1 de `requirements-geo.txt`:

- `pytest -q`: **4 passed**, sin pruebas omitidas.
- Generación y recarga de ambos CSV: 263 centroides y 69.169 pares; la tabla
  de distancias pasa todas las comprobaciones y los cinco pares anteriores.
- Comprobación de dependencias: 126 paquetes compatibles, sin conflictos.

El entorno local de esta comprobación está en `.venv/py310`, ignorado por Git.
Para repetirla en este equipo desde PowerShell:

```powershell
.\.venv\py310\Scripts\python --version
.\.venv\py310\Scripts\python -m pytest -q
.\.venv\py310\Scripts\python -m src.data.zone_distances
```
