# Columnas disponibles y targets

Alcance: las 19 columnas de Yellow Taxi de mayo de 2022, con nombres
normalizados a minúsculas como en el notebook. La predicción se hace antes
de iniciar el viaje, con origen, destino, hora prevista y pasajeros declarados.
Esta decisión prevalece sobre las sugerencias exploratorias del notebook.
No se crean variables ni se modifica el entrenamiento en esta tarea (D5).

## Decisión por columna

«Pre (condicional)» significa que la app debe proporcionar ese dato antes de
predecir; el registro histórico es solo una aproximación de esa entrada.
Los importes efectivamente cobrados se consideran post-viaje, aunque algunos
recargos puedan estimarse por reglas antes de salir.

| Columna | Disponibilidad | Decisión y motivo |
|---|---|---|
| `vendorid` | Pre (condicional) | Excluir del modelo inicial: proveedor del taxímetro, no disponible si aún no se asignó taxi. |
| `tpep_pickup_datetime` | Pre (condicional) | Usar como aproximación de la hora prevista de recogida, que debe aportar la app. El dato histórico es la activación real del taxímetro. |
| `tpep_dropoff_datetime` | Post | Solo para construir el target de duración: se conoce al terminar. |
| `passenger_count` | Pre (condicional) | Admitir si lo declara el pasajero antes de solicitar la estimación. |
| `trip_distance` | Post | Excluir: distancia recorrida medida por el taxímetro; usar posteriormente la tabla geográfica independiente del viaje. |
| `ratecodeid` | Post | Excluir como entrada: es el código tarifario final. Puede filtrar la población de entrenamiento, pero no se entrega al predictor. |
| `store_and_fwd_flag` | Post | Excluir: describe el almacenamiento/envío del registro, no el viaje solicitado. |
| `pulocationid` | Pre (condicional) | Admitir: zona de recogida solicitada; el registro histórico representa la recogida efectiva. |
| `dolocationid` | Pre (condicional) | Admitir solo si el usuario indica destino; históricamente registra la zona de llegada efectiva, que puede diferir. |
| `payment_type` | Post | Excluir: resultado del pago, incluidas disputas y anulaciones. |
| `fare_amount` | Post | Target de tarifa; nunca entrada de ninguno de los dos modelos. |
| `extra` | Post | Excluir: extras efectivamente cobrados, relacionados con la tarifa. |
| `mta_tax` | Post | Excluir: impuesto efectivamente registrado según tarifa aplicada. |
| `tip_amount` | Post | Excluir: propina registrada después del servicio. |
| `tolls_amount` | Post | Excluir: peajes de la ruta efectivamente recorrida. |
| `improvement_surcharge` | Post | Excluir: recargo registrado en la factura, aunque su regla pueda conocerse antes. |
| `total_amount` | Post | Excluir: incluye la tarifa objetivo y otros cobros; fuga directa de información. |
| `congestion_surcharge` | Post | Excluir: recargo efectivamente cobrado. |
| `airport_fee` | Post | Excluir: cargo aeroportuario efectivamente registrado. |

## Targets acordados para revisión

- **Tarifa:** `fare_amount`, en USD, importe del taxímetro. No incluye propina,
  peajes ni los impuestos/recargos almacenados en otras columnas. No se predice
  `total_amount` ni se presenta esta salida como precio final completo.
  El primer modelo se limita a tarifa estándar (`ratecodeid == 1`); tarifas
  especiales quedan fuera de su alcance. Ese filtro no convierte el código
  final en una entrada disponible antes del viaje.
- **Duración:** `duration_min = (tpep_dropoff_datetime - tpep_pickup_datetime)
  .total_seconds() / 60`, en minutos. Representa el intervalo entre activación
  y desactivación del taxímetro; no incluye la espera previa a la recogida.
  Solo son etiquetas válidas las fechas presentes y duraciones positivas.
  Su cálculo pertenece al procesamiento posterior; aquí solo se define.
- No usar la tarifa real para predecir duración ni la duración real para
  predecir tarifa. La hora de llegada estimada se obtendrá sumando la duración
  predicha a la hora de recogida; no es un tercer target.

## Aprobación

- [ ] Isaac revisó y aprobó la tabla y los targets.
- [ ] Ruby revisó y aprobó la tabla y los targets.

Estado: propuesta documentada; la tarea se cierra cuando ambos aprueben.

Referencia: [diccionario oficial TLC](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf).
El diccionario vigente incluye campos de años posteriores; esta tabla se
limita al esquema de 2022 utilizado por el proyecto.
