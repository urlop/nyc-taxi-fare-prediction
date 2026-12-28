# Model selection · May 2022

**LightGBM V2 is the pre-trip benchmark.** It had the lowest test MAE and
RMSE for both targets among models using information available at pickup.
Its average absolute errors were **$1.94 and 3.82 minutes**. Compared with
the tuned tree, test MAE fell by 2.8% for fare and 3.7% for duration.
The lead over XGBoost V2 was small ($0.007 and 0.028 minutes per trip).

Train covers May 1–24 and test covers May 25–31 by pickup time. MAE is the
average absolute error. RMSE gives more weight to large errors. Lower is
better for both. **R²** shows the percentage of variation explained by the
model. A fare R² of 90.01% does not mean 90.01% of fares were correct.

V1 uses hour, weekday and both zone IDs. V2 adds both centroid coordinates
for each zone and the distance between centroids. The linear and tree
baselines use the same nine inputs as V2.

## Standard fare in USD

2,600,799 train and 672,371 test trips with `ratecodeid == 1`. The target
is `fare_amount`, excluding tips, tolls and separate surcharges.

| Model | Train MAE | Train RMSE | Train R² | Test MAE | Test RMSE | Test R² |
|---|---:|---:|---:|---:|---:|---:|
| Linear regression | 2.2627 | 3.3492 | 86.28% | 2.2824 | 3.3445 | 86.52% |
| Tree, depth 10 | 2.1375 | 3.1527 | 87.84% | 2.1730 | 3.1789 | 87.82% |
| Tuned tree | 1.8930 | 2.8607 | 89.99% | 1.9955 | 2.9686 | 89.38% |
| XGBoost V1 | 1.9153 | 2.8596 | 90.00% | 1.9908 | 2.9461 | 89.54% |
| LightGBM V1 | 1.9158 | 2.8923 | 89.77% | 1.9802 | 2.9470 | 89.54% |
| XGBoost V2 | 1.8720 | 2.8139 | 90.32% | 1.9469 | 2.8892 | 89.94% |
| **LightGBM V2** | 1.8691 | 2.8162 | 90.30% | **1.9399** | **2.8795** | **90.01%** |

## Duration in minutes

2,715,746 train and 705,311 test trips. Duration is drop-off time minus pickup time.

| Model | Train MAE | Train RMSE | Train R² | Test MAE | Test RMSE | Test R² |
|---|---:|---:|---:|---:|---:|---:|
| Linear regression | 4.6769 | 6.8874 | 72.36% | 4.8280 | 7.0142 | 70.52% |
| Tree, depth 10 | 4.0588 | 5.9844 | 79.14% | 4.3228 | 6.4035 | 75.43% |
| Tuned tree | 3.5138 | 5.2932 | 83.68% | 3.9678 | 5.9642 | 78.68% |
| XGBoost V1 | 3.5404 | 5.3059 | 83.60% | 3.9004 | 5.8052 | 79.80% |
| LightGBM V1 | 3.4970 | 5.2600 | 83.88% | 3.8536 | 5.7641 | 80.09% |
| XGBoost V2 | 3.4769 | 5.2409 | 84.00% | 3.8493 | 5.7680 | 80.06% |
| **LightGBM V2** | 3.4409 | 5.1896 | 84.31% | **3.8210** | **5.7348** | **80.29%** |

## V3 experiment with recorded distance

V3 adds metered distance to V1. This information becomes available after
the ride. The demo substitutes an OSRM route estimate. The May data lack
exact endpoints, so these scores cannot measure the demo's V3 accuracy.

| Model and target | Train MAE | Train RMSE | Train R² | Test MAE | Test RMSE | Test R² |
|---|---:|---:|---:|---:|---:|---:|
| XGBoost V3 · USD | 1.1804 | 1.8386 | 95.87% | 1.2755 | 1.9196 | 95.56% |
| LightGBM V3 · USD | 1.1691 | 1.8235 | 95.93% | 1.2611 | 1.8824 | 95.73% |
| XGBoost V3 · min | 2.8702 | 4.4909 | 88.25% | 3.3050 | 5.1670 | 84.00% |
| LightGBM V3 · min | 2.8357 | 4.4409 | 88.51% | 3.2737 | 5.1205 | 84.29% |

## Reproduce and try the demo

Run `python -m src.models.compare` with Python 3.10, the [V2 splits](data_card.md)
and saved models. It reports missing files and scores the available ones.
V1 files from commit `735bdd3` go directly under `models/boosting/`.
See [boosting training](boosting.md) for V2 and V3 and the [demo setup](local_map.md)
for the linear and tree artifacts. Only saved models evaluated on the same
splits are included. Recheck the choice on a new month before generalizing.

In the [local demo](local_map.md), choose two points and click **Estimate trip**
to see LightGBM V3 with proportional margins based on test WAPE. Airport fare rules and ferry transfers
are handled separately from the model scores above.
