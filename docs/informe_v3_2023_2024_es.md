# LightGBM V3 con dos años de viajes y feriados de Nueva York

**El error medio en prueba fue de 2,16 USD para la tarifa estándar y de 3,56 minutos para la duración.** Frente a V3 entrenado en mayo de 2022, el error bajó un 59,9 % y un 7,1 %, respectivamente, al evaluar los mismos viajes de 2024. En esa comparación cambian el periodo, los precios y la cantidad de datos disponibles.

**El calendario mejoró las predicciones sobre todo en feriados.** Frente a los mismos modelos de 2023–2024 sin calendario, el error absoluto medio bajó un 5,76 % en tarifa y un 7,07 % en duración en días festivos. En el trimestre completo las mejoras fueron del 0,35 % y 0,63 %, respectivamente. La mayor parte de la mejora frente al modelo de mayo de 2022 ya se observa al actualizar los datos de entrenamiento.

## Resultados en números enteros y porcentajes

Para conservar la precisión, los errores de tarifa se redondean al centavo de dólar y los de duración al segundo. Un sesgo negativo indica que el modelo subestima el valor real. P90 indica el error absoluto que el 90 % de los viajes no supera antes de redondear. Las columnas con raya no se calcularon en entrenamiento.

| Objetivo | V3 | Muestra | Viajes | MAE | RMSE | Sesgo | P90 | WAPE | R² |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| Tarifa (centavos) | Mayo 2022 | Prueba | 9.841.734 | 537 | 723 | -534 | 1139 | 30,65 % | 65,96 % |
| Tarifa (centavos) | Sin calendario | Entrenamiento | 61.253.120 | 182 | 284 | — | — | 10,66 % | 94,68 % |
| Tarifa (centavos) | Sin calendario | Prueba | 9.841.734 | 216 | 353 | -87 | 503 | 12,34 % | 91,90 % |
| Tarifa (centavos) | Con calendario | Entrenamiento | 61.253.120 | 181 | 283 | — | — | 10,63 % | 94,71 % |
| Tarifa (centavos) | Con calendario | Prueba | 9.841.734 | 216 | 352 | -88 | 500 | 12,30 % | 91,93 % |
| Duración (segundos) | Mayo 2022 | Prueba | 10.234.845 | 230 | 372 | -116 | 547 | 22,15 % | 78,87 % |
| Duración (segundos) | Sin calendario | Entrenamiento | 63.786.998 | 187 | 297 | — | — | 19,27 % | 84,74 % |
| Duración (segundos) | Sin calendario | Prueba | 10.234.845 | 215 | 352 | -90 | 500 | 20,72 % | 81,11 % |
| Duración (segundos) | Con calendario | Entrenamiento | 63.786.998 | 186 | 295 | — | — | 19,16 % | 84,97 % |
| Duración (segundos) | Con calendario | Prueba | 10.234.845 | 214 | 349 | -92 | 496 | 20,59 % | 81,34 % |

## 1. Datos y controles previos

Se procesaron los 24 archivos mensuales de taxis amarillos de la [NYC Taxi and Limousine Commission](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) entre enero de 2023 y diciembre de 2024. Se eligieron dos años completos para cubrir las estaciones y repetir fechas festivas bajo un régimen de tarifas comparable.

| Periodo de recogida | Filas originales | Viajes válidos para duración | Con tarifa estándar | Días | Días festivos |
|---|---:|---:|---:|---:|---:|
| Entrenamiento · ene 2023 a sep 2024 | 68.331.435 | 63.786.998 | 61.253.120 | 639 | 26 |
| Prueba · oct a dic 2024 | 11.148.511 | 10.234.845 | 9.841.734 | 92 | 5 |
| Total | 79.479.946 | 74.021.843 | 71.094.854 | 731 | 31 |

Se descartaron 5.458.103 registros (6,87 %) y se conservó el 93,13 %. Los viajes con tarifa estándar representan el 96,05 % de los registros limpios. Se imputó el código de tarifa en el 6,10 % de esos registros. Los 731 días tienen datos. Septiembre de 2023 tuvo el menor volumen mensual limpio (2.623.606) y octubre de 2024 el mayor (3.525.410).

- Se agruparon duplicados por proveedor, horarios, zonas y distancia. Se eliminaron reversiones completas, importes negativos y recogidas fuera del mes del archivo.
- Se exigieron zonas 1–263, tarifa entre 2,50 y 500 USD, duración entre 1 y 180 minutos, distancia positiva de hasta 100 millas y velocidad media de hasta 80 mph. Se filtraron tarifas por milla extremas para viajes estándar de al menos 0,3 millas. El [código de limpieza](../src/data/history.py) incluye todos los límites.
- Se imputaron 4.516.565 códigos de tarifa ausentes. Se asignó el código 2 a viajes de 70 USD con JFK como extremo y el 1 al resto. Esta aproximación puede clasificar mal tarifas especiales. El código determina la muestra de tarifa y queda fuera de las entradas de V3.
- Las columnas de distancia, recogida y objetivos quedaron sin vacíos. La última llegada de entrenamiento fue el 30/09/2024 a las 23:59:58. La primera recogida de prueba fue el 01/10/2024 a las 00:00:02. Se excluyeron viajes de entrenamiento que cruzaban el corte. Las medianas de referencia de la demo se calcularon solo con entrenamiento, con al menos cinco viajes estándar por par de zonas.

### Diferencias observadas antes del entrenamiento

Las tarifas corresponden al importe base `fare_amount` en viajes estándar. La duración se calculó restando recogida a llegada. Duración y distancia incluyen todos los tipos de tarifa admitidos.

| Periodo y tipo de día | Viajes | Tarifa media / mediana (USD) | Duración media / mediana (min) | Distancia media (km) |
|---|---:|---:|---:|---:|
| Entrenamiento · ordinario | 61.721.913 | 17,03 / 13,50 | 16,26 / 12,72 | 5,42 |
| Entrenamiento · festivo | 2.065.085 | 16,92 / 12,80 | 15,09 / 11,82 | 6,05 |
| Prueba · ordinario | 9.838.349 | 17,55 / 13,58 | 17,37 / 13,68 | 5,24 |
| Prueba · festivo | 396.496 | 16,88 / 12,80 | 15,48 / 12,07 | 5,72 |

En prueba, los viajes festivos recorrieron en promedio 0,48 km más y duraron 1,89 minutos menos. La mezcla de zonas, horas y tipos de viaje también cambia. Estas diferencias por sí solas no permiten atribuir el efecto al tráfico.

## 2. Evaluación del modelo

Se entrenaron dos LightGBM por variante, uno por objetivo, con todos los viajes elegibles del entrenamiento. Se fijaron 200 árboles, hasta 63 hojas, tasa de aprendizaje 0,1 y semilla 42. La variante base utiliza hora local, día de la semana, zonas de origen y destino como categorías y distancia registrada en kilómetros. La variante de la demo añade `is_holiday`. Ambos entrenamientos nuevos usan la misma configuración y el mismo corte temporal. No se ajustaron hiperparámetros sobre la prueba.

El [calendario compartido](../app/map/holidays.json) se generó con `holidays==0.85`, subdivisión NY y fechas observadas. Incluye feriados federales, fechas estatales y conmemoraciones como el día de elecciones. La etiqueta no implica que todos los negocios cierren. El modelo recibe un indicador binario, sin identificar la festividad. No incluye desfiles, clima, eventos locales ni tráfico en vivo. Véase también el [calendario federal de referencia](https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/).

### Tarifa (USD)

| Modelo | Conjunto | MAE | RMSE | R² | WAPE |
|---|---|---:|---:|---:|---:|
| V3 sin calendario | Entrenamiento | 1,815 | 2,837 | 94,68 % | 10,66 % |
| V3 con calendario | Entrenamiento | 1,810 | 2,830 | 94,71 % | 10,63 % |
| V3 de mayo de 2022 | Prueba | 5,371 | 7,234 | 65,96 % | 30,65 % |
| V3 sin calendario | Prueba | 2,163 | 3,528 | 91,90 % | 12,34 % |
| V3 con calendario | Prueba | 2,155 | 3,522 | 91,93 % | 12,30 % |

### Duración (min)

| Modelo | Conjunto | MAE | RMSE | R² | WAPE |
|---|---|---:|---:|---:|---:|
| V3 sin calendario | Entrenamiento | 3,125 | 4,955 | 84,74 % | 19,27 % |
| V3 con calendario | Entrenamiento | 3,108 | 4,918 | 84,97 % | 19,16 % |
| V3 de mayo de 2022 | Prueba | 3,832 | 6,200 | 78,87 % | 22,15 % |
| V3 sin calendario | Prueba | 3,584 | 5,862 | 81,11 % | 20,72 % |
| V3 con calendario | Prueba | 3,561 | 5,825 | 81,34 % | 20,59 % |

MAE es el error absoluto medio. RMSE da más peso a errores grandes. R² mide la variabilidad explicada. WAPE divide la suma de errores absolutos por la suma de valores reales. Un WAPE menor es mejor. No equivale a un porcentaje de viajes acertados.

En prueba, V3 con calendario subestimó la tarifa en promedio 0,88 USD y la duración 1,53 minutos. El 90 % de los errores absolutos quedó por debajo de 5,00 USD y 8,27 minutos, respectivamente, con redondeo. La demo aplica ±12,30 % y ±20,59 % al valor estimado como orientación. Esos márgenes no garantizan una cobertura determinada.

## 3. Qué aporta el calendario

Cada par de cifras muestra el MAE **sin calendario → con calendario**. Las filas de meses, tipos de día y zonas son desgloses del mismo trimestre.

| Prueba | Viajes con tarifa estándar | MAE tarifa (USD) | Viajes para duración | MAE duración (min) |
|---|---:|---:|---:|---:|
| Trimestre | 9.841.734 | 2,163 → 2,155 | 10.234.845 | 3,584 → 3,561 |
| Octubre | 3.379.669 | 1,977 → 1,976 | 3.525.410 | 3,322 → 3,318 |
| Noviembre | 3.238.355 | 1,985 → 1,975 | 3.361.562 | 3,317 → 3,288 |
| Diciembre | 3.223.710 | 2,536 → 2,523 | 3.347.873 | 4,129 → 4,093 |
| Misma zona | 394.630 | 1,371 → 1,370 | 396.839 | 1,969 → 1,968 |
| Distintas zonas | 9.447.104 | 2,196 → 2,188 | 9.838.006 | 3,649 → 3,626 |
| Ordinarios | 9.463.428 | 2,163 → 2,160 | 9.838.349 | 3,574 → 3,561 |
| Festivos | 378.306 | 2,169 → 2,044 | 396.496 | 3,835 → 3,564 |
| 14 oct · Día de Colón | 88.517 | 1,856 → 1,905 | 93.761 | 3,245 → 3,447 |
| 5 nov · Elecciones | 86.854 | 1,748 → 1,495 | 90.372 | 3,068 → 2,614 |
| 11 nov · Veteranos | 87.271 | 2,108 → 2,341 | 92.541 | 3,594 → 4,184 |
| 28 nov · Acción de Gracias | 68.178 | 2,580 → 2,193 | 70.458 | 4,721 → 3,522 |
| 25 dic · Navidad | 47.486 | 3,044 → 2,548 | 49.364 | 5,547 → 4,420 |

El calendario mejoró ambos objetivos en tres de las cinco fechas. En Acción de Gracias el error de duración bajó 1,20 minutos y en Navidad bajó 1,13. En el Día de los Veteranos subió 0,59 minutos. Cinco fechas son pocas para generalizar. Conviene validar en un año adicional y estudiar por separado las conmemoraciones y las fechas con grandes cambios de movilidad.

Diciembre fue el mes más difícil. Incluso con calendario se subestimó en promedio 1,33 USD y 2,17 minutos por viaje en sus respectivos conjuntos.

## 4. Demo y límites

- En [la demo local](http://127.0.0.1:8502/), la fecha muestra de inmediato el estado y el nombre del feriado entre 2000 y 2050. La estimación se actualiza al pulsar **Estimate trip**. Para Times Square → Union Square a las 17:30 se observaron 17,30 USD el jueves 21/11/2024 y 16,05 USD el jueves 28/11/2024, Acción de Gracias.
- Los 20 casos proceden exclusivamente de prueba. Hay 7 de octubre, 8 de noviembre y 5 de diciembre. De los 10 cortos (≤3 km) y 10 largos (≥15 km), cada grupo aporta cinco con error bajo y cinco próximos a sus errores medios. Se incluye un festivo por cada cinco. Son ejemplos seleccionados para ilustrar el comportamiento. Las métricas del informe usan todo el conjunto elegible. Los mapas y gráficos de la ciudad resumen los 74.021.843 viajes limpios de 2023–2024, incluidas las tarifas especiales. Las 253 zonas con al menos 30 viajes muestran medianas. Los agregados de la ciudad solo sirven para visualización.
- La tarifa estándar excluye propinas, peajes y recargos. La demo aplica aparte la [tarifa JFK–Manhattan de 70 USD](https://www.nyc.gov/site/tlc/passengers/taxi-fare.page), consistente con la mediana del código 2. Las tarifas especiales de Newark quedan fuera del modelo de tarifa.
- **La distancia registrada se conoce al finalizar el viaje.** Usarla en prueba mide el rendimiento condicionado a esa información futura. El planificador la sustituye por la distancia estimada con OSRM. El histórico público contiene zonas y carece de puntos exactos para reproducir esas rutas. El siguiente paso es validar con rutas estimadas antes de salir y resultados reales emparejados. Las fechas futuras mantienen la escala de precios de 2023–2024.

## Reproducción

La [demo con Docker](local_map.md) utiliza los [pesos y las referencias guardadas](../app/runtime/) sin entrenar. Para repetir el análisis, seguir la [guía de ejecución](local_map.md#rebuild-v3) con Python 3.10. La ejecución local utilizó Python 3.10.22. Los viajes originales y las particiones permanecen fuera de Git.

- `data/processed/history/{train,test}/` contiene las particiones mensuales. En la carpeta superior están `monthly.csv`, `summary.csv`, `rates.csv`, `holidays.csv` y `reference.parquet`.
- `models/boosting/history/` contiene modelos, predicciones de prueba del modelo con calendario y resultados por segmento en `*_scores.json`.
- [Casos de la demo](../app/map/gallery.json) y [pruebas de procedencia y predicción](../tests/test_history.py). Cada ejemplo conserva el mes de recogida y el índice de fila de su archivo de prueba.


## Anexo · Todas las métricas de prueba por segmento

Los importes están en centavos de dólar y las duraciones en segundos. Los porcentajes se calcularon antes del redondeo. Cada segmento es un subconjunto de la misma prueba, por lo que sus tamaños no deben sumarse.

### Tarifa (centavos) · Mayo 2022

| Segmento | Viajes | MAE | RMSE | Sesgo | P90 | WAPE | R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Octubre | 3.379.669 | 525 | 695 | -522 | 1095 | 29,87 % | 68,05 % |
| Noviembre | 3.238.355 | 509 | 683 | -506 | 1067 | 29,59 % | 68,23 % |
| Diciembre | 3.223.710 | 579 | 789 | -576 | 1257 | 32,50 % | 61,83 % |
| Misma zona | 394.630 | 228 | 394 | -220 | 478 | 29,31 % | 48,50 % |
| Distintas zonas | 9.447.104 | 550 | 734 | -548 | 1155 | 30,68 % | 65,19 % |
| Ordinarios | 9.463.428 | 541 | 727 | -539 | 1145 | 30,86 % | 65,55 % |
| Festivos | 378.306 | 428 | 617 | -421 | 953 | 25,36 % | 75,88 % |
| Día de Colón | 88.517 | 469 | 654 | -466 | 1037 | 27,20 % | 75,57 % |
| Elecciones | 86.854 | 358 | 505 | -353 | 760 | 22,77 % | 80,56 % |
| Veteranos | 87.271 | 531 | 742 | -528 | 1140 | 29,78 % | 69,41 % |
| Acción de Gracias | 68.178 | 367 | 546 | -353 | 832 | 22,17 % | 79,47 % |
| Navidad | 47.486 | 379 | 569 | -357 | 900 | 22,19 % | 77,70 % |

### Tarifa (centavos) · Sin calendario

| Segmento | Viajes | MAE | RMSE | Sesgo | P90 | WAPE | R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Octubre | 3.379.669 | 198 | 314 | -66 | 449 | 11,26 % | 93,47 % |
| Noviembre | 3.238.355 | 199 | 318 | -61 | 450 | 11,54 % | 93,10 % |
| Diciembre | 3.223.710 | 254 | 418 | -134 | 623 | 14,24 % | 89,29 % |
| Misma zona | 394.630 | 137 | 278 | -40 | 281 | 17,59 % | 74,31 % |
| Distintas zonas | 9.447.104 | 220 | 356 | -89 | 510 | 12,25 % | 91,83 % |
| Ordinarios | 9.463.428 | 216 | 353 | -92 | 504 | 12,32 % | 91,87 % |
| Festivos | 378.306 | 217 | 342 | 45 | 487 | 12,85 % | 92,57 % |
| Día de Colón | 88.517 | 186 | 304 | -5 | 404 | 10,76 % | 94,73 % |
| Elecciones | 86.854 | 175 | 249 | 89 | 378 | 11,12 % | 95,27 % |
| Veteranos | 87.271 | 211 | 384 | -73 | 473 | 11,84 % | 91,82 % |
| Acción de Gracias | 68.178 | 258 | 368 | 130 | 557 | 15,60 % | 90,70 % |
| Navidad | 47.486 | 304 | 427 | 149 | 663 | 17,82 % | 87,44 % |

### Tarifa (centavos) · Con calendario

| Segmento | Viajes | MAE | RMSE | Sesgo | P90 | WAPE | R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Octubre | 3.379.669 | 198 | 315 | -67 | 449 | 11,25 % | 93,45 % |
| Noviembre | 3.238.355 | 198 | 318 | -65 | 447 | 11,49 % | 93,10 % |
| Diciembre | 3.223.710 | 252 | 416 | -133 | 618 | 14,17 % | 89,38 % |
| Misma zona | 394.630 | 137 | 278 | -40 | 281 | 17,58 % | 74,36 % |
| Distintas zonas | 9.447.104 | 219 | 355 | -90 | 508 | 12,20 % | 91,86 % |
| Ordinarios | 9.463.428 | 216 | 353 | -90 | 502 | 12,31 % | 91,90 % |
| Festivos | 378.306 | 204 | 343 | -37 | 458 | 12,11 % | 92,52 % |
| Día de Colón | 88.517 | 191 | 331 | -88 | 445 | 11,04 % | 93,73 % |
| Elecciones | 86.854 | 149 | 225 | 12 | 319 | 9,51 % | 96,14 % |
| Veteranos | 87.271 | 234 | 427 | -159 | 564 | 13,14 % | 89,87 % |
| Acción de Gracias | 68.178 | 219 | 334 | 51 | 467 | 13,26 % | 92,32 % |
| Navidad | 47.486 | 255 | 383 | 69 | 556 | 14,92 % | 89,90 % |

### Duración (segundos) · Mayo 2022

| Segmento | Viajes | MAE | RMSE | Sesgo | P90 | WAPE | R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Octubre | 3.525.410 | 215 | 339 | -101 | 505 | 20,61 % | 81,60 % |
| Noviembre | 3.361.562 | 213 | 342 | -91 | 496 | 21,06 % | 80,82 % |
| Diciembre | 3.347.873 | 263 | 430 | -156 | 648 | 24,78 % | 74,73 % |
| Misma zona | 396.839 | 122 | 245 | -52 | 260 | 32,17 % | 58,90 % |
| Distintas zonas | 9.838.006 | 234 | 376 | -118 | 556 | 22,01 % | 78,46 % |
| Ordinarios | 9.838.349 | 230 | 372 | -122 | 547 | 22,05 % | 79,05 % |
| Festivos | 396.496 | 231 | 381 | 35 | 534 | 24,91 % | 72,52 % |
| Día de Colón | 93.761 | 202 | 341 | -35 | 470 | 20,73 % | 81,13 % |
| Elecciones | 90.372 | 182 | 281 | 73 | 403 | 20,89 % | 80,86 % |
| Veteranos | 92.541 | 231 | 402 | -94 | 545 | 22,40 % | 76,62 % |
| Acción de Gracias | 70.458 | 268 | 426 | 155 | 585 | 31,64 % | 55,57 % |
| Navidad | 49.364 | 325 | 486 | 166 | 744 | 37,50 % | 38,84 % |

### Duración (segundos) · Sin calendario

| Segmento | Viajes | MAE | RMSE | Sesgo | P90 | WAPE | R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Octubre | 3.525.410 | 199 | 317 | -73 | 459 | 19,13 % | 83,93 % |
| Noviembre | 3.361.562 | 199 | 323 | -66 | 453 | 19,71 % | 82,90 % |
| Diciembre | 3.347.873 | 248 | 410 | -132 | 601 | 23,32 % | 77,03 % |
| Misma zona | 396.839 | 118 | 237 | -37 | 241 | 31,14 % | 61,58 % |
| Distintas zonas | 9.838.006 | 219 | 356 | -92 | 509 | 20,57 % | 80,76 % |
| Ordinarios | 9.838.349 | 214 | 351 | -96 | 499 | 20,57 % | 81,31 % |
| Festivos | 396.496 | 230 | 367 | 62 | 529 | 24,77 % | 74,39 % |
| Día de Colón | 93.761 | 195 | 321 | -11 | 440 | 19,97 % | 83,27 % |
| Elecciones | 90.372 | 184 | 269 | 97 | 412 | 21,11 % | 82,51 % |
| Veteranos | 92.541 | 216 | 380 | -73 | 494 | 20,87 % | 79,14 % |
| Acción de Gracias | 70.458 | 283 | 425 | 191 | 623 | 33,47 % | 55,69 % |
| Navidad | 49.364 | 333 | 477 | 205 | 756 | 38,35 % | 40,96 % |

### Duración (segundos) · Con calendario

| Segmento | Viajes | MAE | RMSE | Sesgo | P90 | WAPE | R² |
|---|---:|---:|---:|---:|---:|---:|---:|
| Octubre | 3.525.410 | 199 | 317 | -74 | 458 | 19,11 % | 83,96 % |
| Noviembre | 3.361.562 | 197 | 321 | -72 | 447 | 19,54 % | 83,11 % |
| Diciembre | 3.347.873 | 246 | 406 | -130 | 594 | 23,12 % | 77,48 % |
| Misma zona | 396.839 | 118 | 237 | -36 | 240 | 31,13 % | 61,52 % |
| Distintas zonas | 9.838.006 | 218 | 353 | -94 | 504 | 20,44 % | 81,00 % |
| Ordinarios | 9.838.349 | 214 | 349 | -93 | 497 | 20,50 % | 81,51 % |
| Festivos | 396.496 | 214 | 358 | -47 | 485 | 23,02 % | 75,62 % |
| Día de Colón | 93.761 | 207 | 362 | -125 | 491 | 21,22 % | 78,69 % |
| Elecciones | 90.372 | 157 | 238 | 5 | 341 | 17,99 % | 86,30 % |
| Veteranos | 92.541 | 251 | 448 | -192 | 605 | 24,30 % | 70,95 % |
| Acción de Gracias | 70.458 | 211 | 325 | 72 | 459 | 24,97 % | 74,16 % |
| Navidad | 49.364 | 265 | 390 | 107 | 607 | 30,56 % | 60,54 % |
