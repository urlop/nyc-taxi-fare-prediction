# Pre-trip inputs and prediction targets

The May 2022 yellow taxi dataset has 19 columns. Names follow the notebook's
lowercase convention. The app estimates fare and duration before pickup.
Historical pickup times and zones approximate the rider's request and may differ
from it. Use the decisions below for modeling. Feature creation belongs to D5.

## Targets

- **Fare (USD)** uses `fare_amount` for standard trips (`ratecodeid == 1`).
  It excludes tips, tolls, taxes and separately recorded surcharges.
- **Duration (minutes)** equals `(tpep_dropoff_datetime - tpep_pickup_datetime).dt.total_seconds() / 60`.
  Require both timestamps and a positive interval. This excludes waiting before pickup.

Neither observed target can serve as an input to either model.

## Column decisions

| Column | Availability | Decision and reason |
|---|---|---|
| `vendorid` | Conditional pre-trip | Exclude initially. The provider is unknown until a taxi is assigned. |
| `tpep_pickup_datetime` | Conditional pre-trip | Use the requested pickup time. The historical value records meter activation. |
| `tpep_dropoff_datetime` | Post-trip | Use only to calculate duration. |
| `passenger_count` | Conditional pre-trip | Use if the rider supplies the count. |
| `trip_distance` | Post-trip | Exclude measured mileage. Zone centroids provide a pre-trip estimate. |
| `ratecodeid` | Post-trip | Use the final rate code only to select training rows. |
| `store_and_fwd_flag` | Post-trip | Exclude. It describes record transmission. |
| `pulocationid` | Conditional pre-trip | Use the requested pickup zone. |
| `dolocationid` | Conditional pre-trip | Use the destination if the rider provides it. |
| `payment_type` | Post-trip | Exclude. It records the payment outcome. |
| `fare_amount` | Post-trip | Fare target only. |
| `extra` | Post-trip | Exclude billed extras. |
| `mta_tax` | Post-trip | Exclude tax based on the applied rate. |
| `tip_amount` | Post-trip | Exclude the recorded tip. |
| `tolls_amount` | Post-trip | Exclude tolls paid on the actual route. |
| `improvement_surcharge` | Post-trip | Exclude the billed improvement charge. |
| `total_amount` | Post-trip | Exclude. The total includes the fare target. |
| `congestion_surcharge` | Post-trip | Exclude the actual congestion charge. |
| `airport_fee` | Post-trip | Exclude the airport fee collected. |

## Review

- [ ] Isaac approved the column decisions and targets.
- [ ] Ruby approved the column decisions and targets.

[Source: TLC Yellow Taxi data dictionary](https://www.nyc.gov/assets/tlc/downloads/pdf/data_dictionary_trip_records_yellow.pdf)
