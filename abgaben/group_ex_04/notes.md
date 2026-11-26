# Group exercise 4 — Parameter estimation

**Model:** pathways (interception → snow+ROS → soil → overflow / interflow / GW) as **3 land-cover HRUs × 4 elevation bands**. Cover soil params fixed; calibrate `mf`, `TT`, `k_ros`.

```bash
cd abgaben/group_ex_04
python calibrate.py             # warmup / cal / val + sensitivity
python check_water_balance.py   # ΣP = ΣQ + ΣET + ΔS
python plot_events.py           # better + bad windows
```

## Structure

```
P, T → interception → snow (+ROS) → soil
                              ├─ overflow → Q (same day)
                              ├─ interflow → Q
                              └─ f_gw · drainage → GW → Q
```

- **Cover:** 12 CAMELS CORINE columns → forest / grass / quick (renormalised). Weights @ 2303 ≈ 0.39 / 0.55 / 0.06.
- **Bands:** 4 equal-area elev quartiles (≈ 665 / 869 / 1069 / 1813 m); T lapsed (−6.5 °C/km).
- **ROS:** `melt_ros = min(SWE, k_ros · P_rain · max(T−TT, 0))`.
- Ex03 reused: `interception`, `snow` (via `snow_ros`), `load`.

## Periods

| | |
|---|---|
| Warmup | 1981–1982 |
| Calibration | 1983–2009 |
| Validation | 2010–2020 |

## Best set (grid: mf × TT × k_ros)

`mf=1.5`, `TT=0.5 °C`, `k_ros=0.2`

| | NSE | Nash-Log | Bias |
|---|---|---|---|
| **Cal** | 0.573 | 0.575 | −0.115 (too wet) |
| **Val** | 0.603 | 0.590 | −0.116 |

Val slightly above Cal here: period difficulty / no strong overfitting on this coarse snow–ROS grid (cover params fixed).

## Sensitivity (one-at-a-time on cal)

| Parameter | Δ fitness |
|---|---|
| **TT** | **0.084** |
| mf | 0.038 |
| k_ros | 0.020 |

## Water balance

`ΣP = ΣQ + ΣET + ΔS`, `S = I + SWE + soil + fast + GW` (area-weighted).

- Cal 1983–2009: residual ≈ 0 → **OK**
- Val 2010–2020: residual ≈ 0 → **OK**

## Event plots

- **Better** (`event_better_2010-07-09_…`): summer 2010 — timing roughly ok.
- **Bad** (`event_bad_2020-01-28_…`): early Feb 2020 — **rain-on-snow** (MeteoSwiss). Peak still low: little SWE left in the pack when the rain hits; ROS cannot melt what is not there.
