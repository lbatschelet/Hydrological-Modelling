# Calibration results — Mühlau (CAMELS-CH 2303)

## Summary

We developed a daily conceptual rainfall–runoff model for the Mühlau catchment with snow accumulation and melt, rain-on-snow enhancement, soil storage with overflow and groundwater pathways, and a scalable soil-evapotranspiration factor (`et_scale`). Three spatial structures were compared under identical forcing and the same free-parameter families: a single lumped unit; three land-cover HRUs (forest, grassland, quick-responding surfaces); and the cover HRUs combined with four elevation bands and a temperature lapse rate. Parameters were identified by differential evolution on the calibration window (1983–2009), with a short L-BFGS-B polish, using the objective \(0.5\,\mathrm{NSE}+0.5\,\mathrm{NSE}_{\log}-0.15\,|\mathrm{bias}|\) after a 1981–1982 warm-up; skill was then evaluated on an independent validation period (2010–2020).

On validation, the lumped model reaches NSE ≈ 0.74 but underestimates runoff (bias ≈ −7%) and is weakest on low flows (\(\mathrm{NSE}_{\log}\) ≈ 0.66). Land-cover disaggregation improves overall fit to NSE ≈ 0.77 with near-zero bias (+3%) and clearly better low-flow reproduction (\(\mathrm{NSE}_{\log}\) ≈ 0.76). Adding elevation bands yields a similar high-flow/timing skill (NSE ≈ 0.77) and the strongest low-flow performance (\(\mathrm{NSE}_{\log}\) ≈ 0.81), with a small positive bias (+2%). Calibration fitness is highest for the banded structure, yet validation NSE does not exceed the cover-only model, which indicates that the extra degrees of freedom mainly refine baseflow behaviour rather than peak-flow skill.

In substantive terms, spatial heterogeneity in land cover is the dominant structural gain relative to a single bucket, while elevation banding is a secondary refinement that improves recession and low-flow dynamics at comparable overall NSE. The calibrated snow parameters remain moderate (limited rain-on-snow weight), whereas a substantially elevated `et_scale` in the distributed setups is required to close the water balance against CAMELS-like evaporative demand—pointing to ET representation as a remaining process uncertainty even though split-sample validation skill is high and temporally stable.

## Skill table

| Structure | Fitness (cal) | Cal NSE | Cal \(\mathrm{NSE}_{\log}\) | Cal bias | Val NSE | Val \(\mathrm{NSE}_{\log}\) | Val bias |
|-----------|---------------|---------|-----------------------------|----------|---------|-----------------------------|----------|
| Lumped    | 0.696         | 0.716   | 0.699                       | −7.6%    | 0.739   | 0.662                       | −7.2%    |
| Cover HRUs | 0.767        | 0.775   | 0.764                       | +1.5%    | 0.774   | 0.756                       | +2.8%    |
| Cover × bands | 0.801    | 0.796   | 0.807                       | +0.4%    | 0.773   | 0.806                       | +2.3%    |

Source JSON: `best_lumped.json`, `best_cover.json`, `best_bands.json`.

## Methods (short)

| Item | Choice |
|------|--------|
| Forcing / Q | CAMELS-CH gauge 2303 (Thur at Jonschwil–Mühlau) |
| Warm-up | 1981–1982 |
| Calibration | 1983–2009 |
| Validation | 2010–2020 |
| Optimiser | `scipy.optimize.differential_evolution` (parallel), then capped L-BFGS-B |
| Objective | \(0.5\,\mathrm{NSE}+0.5\,\mathrm{NSE}_{\log}-0.15\,|\mathrm{bias}|\) on cal |
| Structures | lumped · 3 cover HRUs · cover × 4 elevation bands |

## Calibrated snow / ET (distributed)

| | Cover | Bands |
|--|-------|-------|
| `mf` | 0.66 | 2.55 |
| `TT` [°C] | −0.37 | −0.26 |
| `k_ros` | 0.063 | 0.073 |
| `et_scale` | 2.89 | 3.00 |

## Comparison to CAMELS-CH simulation products (validation)

On 2010–2020, calibrated cover and banded ET recover about **94–95%** of CAMELS `et_sim` annual totals (vs ~60% without `et_scale`), while runoff volume stays close to observed Q (~97–98%). CAMELS `Q_sim` is drier than observed (~88% of Q_obs) over the same window. Monthly ET follows the CAMELS seasonal cycle (summer peak) but remains slightly below `et_sim`; the runoff regime tracks observed Q more closely than CAMELS `Q_sim` in several months.

Figures: `figures/et_compare_monthly_val.png`, `et_compare_annual_val.png`, `et_compare_scatter_monthly.png`, `q_compare_monthly_val.png`.

## Interpretation for presentation

1. **Cover beats lumped** on every validation metric → land-cover HRUs are worth the complexity.
2. **Bands ≈ cover on NSE**, but **best \(\mathrm{NSE}_{\log}\)** → elevation helps baseflow/low flows, not bulk peak skill.
3. High `et_scale` is a process flag (ET under-represented at scale=1), not a reason to discard the fit: split-sample NSE is stable (~0.77), and ET is now aligned with CAMELS `et_sim` (~95%).
