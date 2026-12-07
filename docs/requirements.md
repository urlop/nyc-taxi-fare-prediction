# Requirements: NYC Taxi Fare Estimator

| | |
|---|---|
| **Status** | Draft for team review |
| **Version** | 0.1 |
| **Related** | [Course project brief](project_requirements.md) · [EDA notebook](../notebooks/01_rl_eda_yellow_2022_05.ipynb) · [Data](../data/README.md) |

## 1. Introduction

### 1.1 Purpose

This document defines what the NYC Taxi Fare Estimator must do and how well it must do it. It is the reference for the team when building the model, the prediction API and the demo app, and for the mentor when reviewing them.

The product is an app where a passenger checks the **estimated fare and trip duration** of an NYC yellow taxi ride **before taking it**. The estimate comes from a machine learning model trained on 2022 NYC TLC yellow taxi trip records. The app is free and makes money by showing **an ad every time a price is displayed**.

### 1.2 Scope

| In scope | Out of scope |
|---|---|
| Fare estimate (meter fare) for trips with the standard rate | Booking, hailing or dispatching a taxi |
| Trip duration estimate for all valid rates | Payments of any kind |
| Fixed-fare trips (JFK ↔ Manhattan) handled with a rule, not the model | Real-time traffic, road closures or events |
| Pickup and drop-off chosen as NYC TLC taxi zones | Weather data (decided: no weather) |
| One ad shown alongside each price | Green taxis, for-hire vehicles (Uber, Lyft) and price comparison with them |
| Local query history on the device | User accounts, login and cloud sync |
| Prediction API and a demo (notebook and/or simple app) | Tip prediction and tolls estimate |
| Model trained and evaluated on 2022 yellow taxi data | Production mobile app release (iOS/Android stores) |
| | Docker (phase F2) and CI, covered in later phases |

## 2. Actors

| Actor | Type | Needs | What it does in the app |
|---|---|---|---|
| **Passenger** | Primary, human | Know roughly how much a taxi ride will cost and how long it will take before deciding to take it; compare times of day; get the answer fast and without signing up | Enters pickup, drop-off, date/time and number of passengers; reads the estimated fare and duration; sees an ad next to the price; reviews or repeats past queries |
| **Ad provider** | External system | Receive an ad request each time a price is shown; report impressions | Returns an ad to display next to the estimate and counts the impression (e.g. a mobile ad network) |
| **NYC TLC data source** | External system | None (passive) | Provides the yellow taxi trip records (2022 parquet files) and the taxi zone lookup used to train the model and to list the zones in the app. Used offline, not at query time |

## 3. Functional requirements

Priority uses MoSCoW: **M** = Must have, **S** = Should have, **C** = Could have, **W** = Won't have this time.

### 3.1 Trip input

| ID | Requirement | Actor | Priority |
|---|---|---|---|
| FR-01 | The passenger can select the **pickup location** as one of the 263 NYC TLC taxi zones, by searching its name or borough. | Passenger | M |
| FR-02 | The passenger can select the **drop-off location** the same way. | Passenger | M |
| FR-03 | The passenger can set the **pickup date and time**. It defaults to "now". | Passenger | M |
| FR-04 | The passenger can set the **number of passengers** (1 to 6). It defaults to 1. | Passenger | S |
| FR-05 | The app validates the input before requesting an estimate: both zones are set, the zones are valid TLC zones, and the passenger count is in range. It shows a clear message if something is missing. | Passenger | M |
| FR-06 | The passenger can pick a location on a **map of NYC taxi zones** instead of searching by name. | Passenger | C |

### 3.2 Estimate

| ID | Requirement | Actor | Priority |
|---|---|---|---|
| FR-07 | The app shows the **estimated fare** in US dollars for the trip. | Passenger | M |
| FR-08 | The app shows the **estimated trip duration** in minutes and the estimated arrival time (pickup time + duration). | Passenger | M |
| FR-09 | For trips with a fixed fare (JFK ↔ Manhattan), the app shows the **flat fare from the rate rule** instead of a model prediction, and says it is a flat fare. | Passenger | M |
| FR-10 | The app shows the **estimated total** as the fare plus the fixed surcharges that apply (MTA tax, improvement surcharge, congestion surcharge, airport fee, overnight and rush-hour surcharges), with a note that **tips and tolls are not included**. | Passenger | S |
| FR-11 | The app shows the estimate as a **range** (for example, the typical error around the prediction), not only a single number. | Passenger | S |
| FR-12 | For trips the model does not cover (Newark, Nassau/Westchester, negotiated fares, zones marked "Unknown"), the app says that **no estimate is available** instead of showing an unreliable number. | Passenger | M |
| FR-13 | The app shows a short **disclaimer**: the price is an estimate based on 2022 data and the final fare is set by the taxi meter. | Passenger | M |
| FR-14 | The passenger can see how the estimate changes **at other times of the same day** (for example, a small chart by hour). | Passenger | C |

### 3.3 Advertising

| ID | Requirement | Actor | Priority |
|---|---|---|---|
| FR-15 | Each time an estimate is displayed, the app **requests and shows one ad** alongside the price. | Passenger, Ad provider | M |
| FR-16 | The ad is visually **separated from the price** and labeled as an ad, so it cannot be confused with the estimate. | Passenger | M |
| FR-17 | If the ad provider fails or is slow, the **estimate is still shown** without waiting for the ad. | Passenger, Ad provider | M |
| FR-18 | The app **logs ad impressions** (one per price shown) to measure revenue. | Ad provider | S |

### 3.4 History

| ID | Requirement | Actor | Priority |
|---|---|---|---|
| FR-19 | The app keeps a **history of the passenger's past queries** on the device: pickup, drop-off, date/time and the estimate shown. | Passenger | S |
| FR-20 | The passenger can **repeat a past query** from the history with the current date and time. Repeating it counts as a new price shown (and a new ad). | Passenger | S |
| FR-21 | The passenger can **delete** one entry or the whole history. | Passenger | S |
| FR-22 | The passenger can save **favorite trips** (for example, home → work). | Passenger | C |

### 3.5 Prediction service

| ID | Requirement | Actor | Priority |
|---|---|---|---|
| FR-23 | The system exposes a **prediction API** that receives pickup zone, drop-off zone, pickup date/time and passenger count, and returns the estimated fare, duration, total and the rule applied (model or flat fare). | Passenger (through the app) | M |
| FR-24 | The API returns a **clear error** for invalid input (unknown zone, wrong date format, out-of-range values). | Passenger (through the app) | M |
| FR-25 | The API exposes the **model version** used for each estimate. | Passenger (through the app) | S |
| FR-26 | The demo includes a **notebook** that loads the best model, runs predictions on sample trips and shows results on a map of NYC by region. | Passenger (demo audience) | M |

### 3.6 Won't have (this version)

| ID | Requirement | Priority |
|---|---|---|
| FR-27 | Booking or calling a taxi from the app. | W |
| FR-28 | Comparing the estimate with Uber, Lyft or other ride-hailing apps. | W |
| FR-29 | Paying for an ad-free version. | W |
| FR-30 | User accounts and history synced across devices. | W |

## 4. Non-functional requirements

Targets marked *(provisional)* are set from the EDA and must be confirmed once the baseline model is trained.

### 4.1 Performance and latency

| ID | Requirement | Measure |
|---|---|---|
| NFR-01 | The prediction API answers quickly. | p95 latency ≤ 200 ms per request, measured on the API server, excluding network |
| NFR-02 | The passenger sees the estimate quickly. | Estimate on screen ≤ 2 s after tapping "Estimate" on a 4G connection (p95) |
| NFR-03 | Model inference is light enough for the chosen model. | Inference time per trip ≤ 10 ms on a standard laptop CPU; inference time is reported for every compared model |

### 4.2 Model accuracy

> [!IMPORTANT]
> **The accuracy targets below are provisional until the baseline model exists.** They are estimates based on the EDA. Once the baseline is trained and evaluated, the team must confirm or adjust NFR-04, NFR-05 and NFR-06 and update this document.

| ID | Requirement | Measure |
|---|---|---|
| NFR-04 | The fare model is accurate on the standard rate. | MAE ≤ $2.00 and RMSE reported on the held-out test period *(provisional)* |
| NFR-05 | The duration model is accurate. | MAE ≤ 4 minutes on the held-out test period *(provisional)* |
| NFR-06 | The chosen model clearly beats a simple baseline. | MAE at least 20% lower than a baseline using the median fare/duration per pickup → drop-off route |
| NFR-07 | Accuracy is checked by segment, not only on average. | MAE reported by distance band, time band, borough and airport vs non-airport; no segment with MAE above 2× the overall MAE without a documented reason |
| NFR-08 | No data leakage. | Only features known before the trip are used (no measured distance, drop-off time, tip, tolls or total). Evaluation uses a time-based split (later dates in the test set) |
| NFR-09 | The flat-fare rule is exact. | JFK ↔ Manhattan trips return the rate-card flat fare in 100% of test cases |

### 4.3 Availability

| ID | Requirement | Measure |
|---|---|---|
| NFR-10 | The prediction API is available during the demo period. | ≥ 99% uptime during the demo window; for later operation the target is ≥ 99.5% per month |
| NFR-11 | An ad outage never blocks estimates. | 100% of estimates shown when the ad provider is down (see FR-17) |

### 4.4 Scalability

| ID | Requirement | Measure |
|---|---|---|
| NFR-12 | The API handles concurrent users. | ≥ 50 requests per second on a single instance while meeting NFR-01 |
| NFR-13 | The API scales horizontally. | The API is stateless, so more instances can be added behind a load balancer without code changes |
| NFR-14 | Training handles a full year of data. | The training pipeline processes all 2022 yellow taxi trips (~40 M rows) on a laptop with 16 GB RAM, using sampling or chunked processing if needed |

### 4.5 Security and privacy

| ID | Requirement | Measure |
|---|---|---|
| NFR-15 | No personal data is required. | The app works without sign-up, name, email or phone number |
| NFR-16 | Location data stays minimal. | Only taxi zones are sent to the API, never exact GPS coordinates; the API does not store queries linked to a device |
| NFR-17 | Query history stays on the device. | History is stored locally and deleted when the passenger clears it or uninstalls the app |
| NFR-18 | Ads respect the passenger's consent. | Ad personalization follows the platform's consent and tracking settings; no trip history is shared with the ad provider |
| NFR-19 | Communication is encrypted. | All app ↔ API traffic uses HTTPS (TLS 1.2+) |
| NFR-20 | No secrets in the repository. | API keys (for example, the ad provider's) live in environment variables or `.env`, which git ignores |

### 4.6 Usability

| ID | Requirement | Measure |
|---|---|---|
| NFR-21 | Getting an estimate is quick to do. | A first-time user gets an estimate in ≤ 3 taps after choosing the two zones, and in under 30 seconds in a hallway test |
| NFR-22 | The price is easy to read. | Fare and duration are the largest text on the result screen; the ad never covers them |
| NFR-23 | Messages are clear. | Every error or "no estimate" case shows a plain-language message with what to do next |
| NFR-24 | The app is accessible. | Text contrast meets WCAG 2.1 AA; all controls have labels for screen readers |
| NFR-25 | The app speaks English first. | All texts in English; texts kept in one place so Spanish can be added later |

### 4.7 Maintainability and model reproducibility

| ID | Requirement | Measure |
|---|---|---|
| NFR-26 | Results can be reproduced. | Anyone on the team can retrain the model from the raw TLC files with one documented command and get the same metrics (± 1%), using fixed random seeds and the pinned `requirements.txt` (Python 3.10) |
| NFR-27 | Data processing is code, not manual steps. | Cleaning and feature engineering live in `src/` as scripts, not only in notebooks |
| NFR-28 | Models are versioned. | Each saved model records its version, training data period, features, hyperparameters and test metrics |
| NFR-29 | Main components are tested. | `pytest` tests cover input validation, feature building and the flat-fare rule; all tests pass before merging to `main` |
| NFR-30 | The code follows team conventions. | Branches, Conventional Commits and pull requests with 1 review, as described in [CONTRIBUTING.md](../CONTRIBUTING.md) |
| NFR-31 | The model can be updated with new data. | The pipeline accepts other months or years of TLC data without code changes (only the file list changes) |

## 5. Assumptions and constraints

### 5.1 Assumptions

| # | Assumption | If it turns out wrong |
|---|---|---|
| A1 | 2022 trip patterns are a good proxy for the prices passengers see. | Retrain with more recent data (see NFR-31) |
| A2 | Passengers are happy choosing a **taxi zone** instead of an exact address. | Add address search that maps the address to its zone (C priority) |
| A3 | Distance between zones can be estimated from historical trips (median distance per route), since the measured distance is only known after the trip. | Use an external routing service, at extra cost |
| A4 | The rate can be derived from the zones (for example, JFK ↔ Manhattan → flat fare), so the passenger never has to choose it. | Ask the passenger for the destination type |
| A5 | One ad per price shown is acceptable to passengers and does not drive them away. | Reduce ad frequency or test ad formats |
| A6 | The ad provider pays per impression at typical mobile banner or interstitial rates. | Revisit the revenue estimate |

### 5.2 Constraints

| # | Constraint |
|---|---|
| C1 | **Data:** only NYC TLC **yellow taxi** trip records for **2022**, plus the TLC taxi zone lookup. No weather or other external data. |
| C2 | **Fare change on Dec 19, 2022:** the TLC raised taxi fares on that date. The model must treat trips before and after it differently (for example, train on the rate in force or add a feature for it), and the app must state which fare rules it uses. |
| C3 | **Rates covered:** the fare model is trained only on the standard rate (`RatecodeID = 1`, ~91% of trips). JFK uses a rule; Newark, Nassau/Westchester and negotiated fares get no estimate. |
| C4 | **Data quality:** the raw data has duplicates, reversed charges, impossible values and non-random missing values. The cleaning plan in the EDA notebook (section 5.2) must be applied before training. |
| C5 | **Data is never committed** to the repository; each member downloads it as described in `data/README.md`. |
| C6 | **Compute:** training runs on team members' laptops, with no paid cloud resources. |
| C7 | **Tools:** Python 3.10 and the packages pinned in `requirements.txt`; the API uses Flask or FastAPI. |
| C8 | **Schedule:** the project runs from Dec 1, 2026 to the demo on Jan 5, 2027, with a team of 6 people. |
| C9 | **Deployment:** containerization with Docker is planned for phase F2; CI is out of scope for this phase. |
