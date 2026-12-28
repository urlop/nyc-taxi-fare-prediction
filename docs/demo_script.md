# Demo Script — NYC Taxi Fare & Duration Estimator

| Field | Detail |
|---|---|
| **Milestone** | H4 — Final Demo |
| **Date** | Tuesday, January 5, 2027 |
| **Total Slot** | **15 minutes** (12 min presentation + live demo, 3 min Q&A) |
| **Primary Artifacts** | Slides Part 1 (`S1`) + Part 2 (`S2`), Demo Notebook v2 (`V2`), NYC Zone Maps (`V3`), Docker image (`F3`) |
| **Plan B (Fallback)** | Pre-recorded backup demo video (task `Z1`, Angel) |
| **Status** | Draft for team review |

> This script defines the run of show, speaker assignments, timing, live demo trips, and fallback protocol. Rehearsal with stopwatch and backup video recording belong to task **Z1**.

---

## 1. Team Roster & Roles

| Member | Primary Areas in Project | Demo Role |
|---|---|---|
| **Ruby** | Requirements, Git setup, Linear/Tree baselines, Demo Notebook | Opening (problem & requirements) + live demo walkthrough |
| **Iván** | Architecture, MLP (TensorFlow), Inference module (`predict.py`), Docs/Integration | Live demo (pre-trip inference / optional API) + technical Q&A |
| **Esteban** | Cleaning script (`clean.py`), SQL database (`D7`), `pytest` suites | Data cleaning & database pipeline highlights + test Q&A |
| **Isaac** | Consolidated EDA (`D1`), Features (`D5`), Random Forest, Comparative evaluation (`M6`) | EDA findings & data quality + evaluation metrics Q&A |
| **Angel** | Pre-trip targets (`D2`), Zone distances (`D4`), Temporal split (`D6`), Boosting & Final model (`M7`), Backup video (`Z1`) | Modeling strategy, benchmark comparison & final model selection |
| **Lucas** | Data dictionary (`DG`), Demo script (`G1`), Docker (`F2`/`F3`), NYC Maps (`V3`), Slides (`S1`/`S2`) | Spatial visualizations, reproducibility/Docker, timekeeper & slide operator |

---

## 2. Minute-by-Minute Run of Show

| # | Time Window | Duration | Section | Speaker(s) | Visual / Artifact | Key Talking Points & Transition |
|---:|---|---:|---|---|---|---|
| 1 | `0:00 – 1:30` | 1.5 min | **Problem, Product & Requirements** | Ruby | Slides Part 1 (Title + Problem/Req) | Introduce the passenger need: knowing estimated fare **and** duration before boarding. Mention key scope rules (2022 yellow taxis, JFK flat-fare rule, ad-supported concept, zero data leakage, May 2022 rate card note). **Transition:** *"To trust those estimates, we first inspected 3.59M real trips."* |
| 2 | `1:30 – 3:30` | 2.0 min | **Data Quality, EDA & Cleaning Pipeline** | Isaac & Esteban | Slides Part 1 (Cleaning Funnel) | Summarize raw May 2022 TLC volume (3.59M → 3.42M clean, 95.3% retained). Highlight charge/reversal pairs removed on both sides (~1.0%), MNAR `payment_type = 0` block preserved & imputed (3.6%), reproducible cleaning script (`clean.py`), and SQL DB load (`D7`). **Transition:** *"Next, Lucas shows how fares and durations behave across New York City."* |
| 3 | `3:30 – 5:00` | 1.5 min | **Spatial Analysis & NYC Zone Maps** | Lucas | Slides Part 1 (NYC Choropleth Map) / `V3` | Show where volume concentrates (Manhattan short rides) vs. where fares peak (JFK/LGA airports = 11% of trips, 29% of revenue) and midday traffic effect (speed drops to ~8 mph, raising $/mile). **Transition:** *"With those patterns and a leakage-free temporal split, Angel explains our models."* |
| 4 | `5:00 – 7:00` | 2.0 min | **Modeling Strategy, Benchmarks & Selection** | Angel | Slides Part 2 (`M6` / `M8` / `M7`) | Explain pre-trip feature discipline, zone-centroid haversine distance, temporal split (May 1–24 train / May 25–31 test), and two targets (`fare_amount` on `RatecodeID = 1`, `duration_min` on valid rates). Present benchmark comparison (Linear, Decision Tree, Random Forest, XGBoost/LightGBM, MLP), error analysis by zone/hour, and why the final model won (MAE, RMSE, latency). **Transition:** *"Now let's run the selected model live on representative NYC trips."* |
| 5 | `7:00 – 10:30` | 3.5 min | **Live Demo: Notebook & Sample Trips** | Ruby & Iván | Demo Notebook v2 (`V2`) *(+ optional web UI if `A3` active)* | Execute the 5 primary showcase trips (plus Case 6 comparison if time permits) listed in Section 3. Contrast JFK flat-fare rule vs. metered predictions, rush hour vs. 3 AM on the same route, and short vs. long Manhattan trips against May 2022 medians. Point out latency and range/disclaimer. **Transition:** *"Finally, Lucas shows how anyone can reproduce this entire environment."* |
| 6 | `10:30 – 11:30` | 1.0 min | **Reproducibility, Tests & Limitations** | Lucas | Slides Part 2 (Docker + `pytest` summary) | Highlight one-command Docker setup (`F3`), pinned Python 3.10 dependencies, `pytest` coverage (cleaning, zone distances, inference), and key limitations (May 2022 rate card prior to Dec 19, 2022 increase; no weather/live traffic; tips & tolls excluded). |
| 7 | `11:30 – 12:00` | 0.5 min | **Conclusions & Q&A Handoff** | All *(lead: Ruby)* | Conclusions slide *(stays visible during Q&A)* | Restate 3 crisp takeaways (data rigor & zero leakage, model accuracy vs. baseline, reproducible demo). Open floor: *"We welcome your questions and feedback."* |
| 8 | `12:00 – 15:00` | 3.0 min | **Q&A** | All | Conclusions slide + Appendix backup slides | Route questions using Section 4. Keep answers under 40 seconds each. |

> **Pacing checkpoints:** Halfway through the presentation at **`5:00`** (entering modeling). Start live demo no later than **`7:15`**. If behind schedule at **`9:30`**, skip Case 8 and jump directly to conclusions.

---

## 3. Showcase Trips for the Live Demo

All trips fall inside the held-out **test week (May 25–31, 2022)** and align with the team's demo test cases (`docs/demo_cases.md` / task `CT`). Reference fare and duration are medians of real May 2022 trips on the same route (straight-line distance between zone centroids).

| Case # | Category | Pickup Zone (ID) | Drop-off Zone (ID) | Pickup Time | Distance (km) | Reference Fare ($) | Reference Duration (min) | Real Trips | Live Demo Message |
|---:|---|---|---|---|---:|---:|---:|---:|---|
| **1** | Airport — JFK (flat fare) | JFK Airport (`132`) | Midtown Center (`161`) | Thu `2022-05-26 14:00` | 20.3 | $52.00 *(flat)* | 52.8 | 3,801 | Shows the **rule engine** returning the $52 flat fare (`FR-09`) instead of running the metered regression model. |
| **2** | Airport — LaGuardia | LaGuardia Airport (`138`) | Upper East Side South (`237`) | Tue `2022-05-31 20:00` | 7.8 | $30.00 | 30.7 | 1,492 | Metered airport ride with moderate evening traffic. |
| **5** | Manhattan rush hour | Penn Station/Madison Sq West (`186`) | Upper East Side South (`237`) | Thu `2022-05-26 17:30` | 3.2 | $13.00 | 18.5 | 2,867 | Peak weekday congestion across Midtown. |
| **6** *(comparison)* | Same route, night | Penn Station/Madison Sq West (`186`) | Upper East Side South (`237`) | Thu `2022-05-26 03:00` | 3.2 | $13.00 | 18.5 | 2,867 | Contrasts **17:30 vs. 03:00** on the exact same route to show how hour affects duration & fare. |
| **7** | Short trip | Midtown Center (`161`) | Midtown East (`162`) | Wed `2022-05-25 12:00` | 0.5 | $5.50 | 6.0 | 3,114 | Shows the flag-drop minimum dominating short rides. |
| **8** *(if on time)* | Long Manhattan trip | West Village (`249`) | Washington Heights South (`244`) | Fri `2022-05-27 10:00` | 13.0 | $29.00 | 23.7 | 209 | Tests generalization on a ~13 km corridor with lower trip volume. |

---

## 4. Anticipated Q&A Routing

| Likely Question | Primary Responder | Backup |
|---|---|---|
| Why exclude `trip_distance`, `tip_amount`, and `tolls_amount`? | Angel | Isaac |
| Why train only on May 2022, and what about the Dec 19, 2022 fare increase? | Ruby | Angel |
| Why keep `payment_type = 0` rows instead of dropping them? | Isaac | Esteban |
| How does the JFK ↔ Manhattan $52 flat fare interact with the model? | Iván | Ruby |
| How do you prevent data leakage in route distance and validation? | Angel | Isaac |
| Can another developer run the notebook and tests from scratch? | Lucas | Esteban |
| What are the error hotspots (zones/hours) and next improvements? | Angel | Ruby |

---

## 5. Pre-Demo Checklist & Fallback Protocol

### 30 minutes before Demo
- [ ] Clean Docker container (`F3`) or `.venv` verified running with **all cells pre-executed** as a static fallback copy.
- [ ] Screen sharing tested at readable font size (125–150% zoom for notebooks and maps).
- [ ] Backup video (`Z1`) downloaded locally on **two** team members' machines (ready to play in <10 seconds).
- [ ] Notifications silenced; browser tabs closed except slides, notebook, and optional app.
- [ ] Timer open for Lucas (visual cues at `5:00`, `7:00`, `10:30`, `11:30`).

### Fallback Triggers
1. **Notebook kernel crash or environment issue (>20 s delay):** Immediately switch to the pre-executed HTML/notebook copy without debugging live.
2. **Screen-share or network drop by active speaker:** Next speaker picks up using the backup slides; play the `Z1` backup video for the live demo segment.
3. **Time overrun (past `10:30` before reaching Docker slide):** Skip Case 8, summarize Docker & tests in 20 seconds, and move to Conclusions to preserve Q&A time.

---

## 6. Team Approval

- [ ] Ruby
- [ ] Iván
- [ ] Esteban
- [ ] Isaac
- [ ] Angel
- [ ] Lucas
