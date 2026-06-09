# OGTT Insulin Resistance Calculator

This Streamlit app calculates OGTT-derived insulin resistance/sensitivity indices:

- HIRI: hepatic insulin resistance index
- MISI: muscle insulin sensitivity index
- Matsuda index: whole-body insulin sensitivity index

## Input units

- Glucose: mg/dL
- Insulin: μU/mL

## Required columns

| Column | Meaning |
|---|---|
| ID | participant ID |
| G0 | glucose at 0 min, mg/dL |
| G30 | glucose at 30 min, mg/dL |
| G60 | glucose at 60 min, mg/dL |
| G90 | glucose at 90 min, mg/dL |
| G120 | glucose at 120 min, mg/dL |
| I0 | insulin at 0 min, μU/mL |
| I30 | insulin at 30 min, μU/mL |
| I60 | insulin at 60 min, μU/mL |
| I90 | insulin at 90 min, μU/mL |
| I120 | insulin at 120 min, μU/mL |

## Run locally

```bash
cd /Users/sakaguchikazuhiko/Downloads/ogtt_ir_calculator
python3 -m pip install -r requirements.txt
python3 -m streamlit run app.py
```

## Formulas

### HIRI

HIRI = AUC_glucose_0_30 × AUC_insulin_0_30

AUC is calculated by the trapezoidal rule.

### MISI

MISI = glucose decay rate from peak to nadir after peak / mean insulin during OGTT

The app outputs both:

- MISI_positive
- MISI_signed_slope

### Matsuda index

Matsuda index = 10000 / sqrt(G0 × I0 × mean_G × mean_I)

Glucose is mg/dL and insulin is μU/mL.

## References

- Abdul-Ghani MA, Matsuda M, Balas B, DeFronzo RA. Muscle and liver insulin resistance indexes derived from the oral glucose tolerance test. Diabetes Care. 2007;30(1):89–94.
- Matsuda M, DeFronzo RA. Insulin sensitivity indices obtained from oral glucose tolerance testing: comparison with the euglycemic insulin clamp. Diabetes Care. 1999;22(9):1462–1470.
