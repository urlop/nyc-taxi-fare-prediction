# Viajes de taxi amarillo de Nueva York · Mayo de 2022

Fuente: [TLC, mayo de 2022](https://d37ci6vzurychx.cloudfront.net/trip-data/yellow_tripdata_2022-05.parquet).
De 3.588.295 registros originales quedaron 3.421.057 viajes limpios con 20 columnas.

| Archivo | Primera y última recogida (hora local de Nueva York) | Viajes | Tamaño |
|---|---|---:|---:|
| train.parquet | 01/05 00:00:00 – 24/05 23:59:59 | 2.715.746 | 53,72 MB |
| test.parquet | 25/05 00:00:00 – 31/05 23:59:59 | 705.311 | 14,07 MB |

Se reservó la última semana para evaluar viajes futuros, siguiendo el corte del
notebook. Se usa la hora de recogida. Los 855 viajes que empezaron antes del
corte y terminaron después permanecen en train.

Se aplicó la limpieza del PR #6 por separado para que los datos de prueba
no influyan en la imputación de train. Al releer ambos archivos se verificó
que no hay nulos, viajes duplicados según la clave de limpieza ni solapamiento
entre los rangos de recogida. Se conservan campos posteriores al viaje para
análisis y etiquetas. No todas las columnas sirven como entradas del modelo.

## Reproducir

Con Python 3.10 y las dependencias de requirements.txt, guarda el [archivo de mayo](../data/README.md)
en `data/raw/yellow_tripdata_2022-05.parquet` y ejecuta desde la raíz
`python -m src.data.split`. Los dos Parquet se generan en `data/processed/`
y quedan fuera de Git.
