# Group exercise 4 — Parameter estimation

Full scientific write-up and skill table: [`calibration/RESULTS.md`](calibration/RESULTS.md).

## Run

```bash
cd abgaben/group_ex_04
python calibrate_all.py --only bands --polish          # or all variants
python check_water_balance.py
python plot_events.py
python plot_skill.py
python plot_camels_compare.py
```

Calibrated JSON: `calibration/best_{lumped,cover,bands}.json`.

## Model

Daily conceptual pathways: interception → snow (+ ROS) → soil → overflow / interflow / GW.  
Soil ET: `et_scale · PET · √(S/Smax)` (availability-capped).  
Structures compared: **lumped**, **3 cover HRUs**, **cover × 4 elevation bands**.

## Calibration

- Warm-up 1981–82 · Cal 1983–2009 · Val 2010–2020  
- DE (parallel) + capped L-BFGS-B  
- Objective: `0.5·NSE + 0.5·NSE_log − 0.15·|bias|`

## Validation skill (calibrated)

| | Val NSE | Val NSE_log | Val bias |
|--|---------|-------------|----------|
| Lumped | 0.739 | 0.662 | −7.2% |
| Cover HRUs | **0.774** | 0.756 | +2.8% |
| Cover × bands | 0.773 | **0.806** | +2.3% |

**Takeaway:** cover is the main structural gain vs lumped; bands match NSE but improve low flows.

## Events / figures

- `figures/structure_skill.png` — cal/val bars  
- `figures/event_better_*.png` / `event_bad_*.png` — obs vs cover vs bands  
- `figures/et_compare_*.png`, `q_compare_monthly_val.png` — vs CAMELS et_sim / Q_sim  
- Better: summer 2010 · Bad: Feb 2020 ROS (peak still low / SWE-limited)

## vs CAMELS sim (val)

Our ET is pushed toward CAMELS `et_sim` via `et_scale` (~2.9–3.0). Monthly regime and annual totals: see CAMELS compare figures.
