import streamlit as st
import pandas as pd
import numpy as np
from io import BytesIO

APP_TITLE = "OGTT Insulin Resistance Calculator"
APP_VERSION = "1.0"

TIMEPOINTS = [0, 30, 60, 90, 120]
G_COLS = [f"G{t}" for t in TIMEPOINTS]
I_COLS = [f"I{t}" for t in TIMEPOINTS]
REQUIRED_COLS = ["ID"] + G_COLS + I_COLS

st.set_page_config(page_title=f"{APP_TITLE} v{APP_VERSION}", layout="wide")
st.title(APP_TITLE)
st.caption(f"Version {APP_VERSION}")

st.markdown("""
This app calculates OGTT-derived insulin resistance/sensitivity indices:

- **HIRI**: hepatic insulin resistance index  
- **MISI**: muscle insulin sensitivity index  
- **Matsuda index**: whole-body insulin sensitivity index

Input units are the standard Japanese clinical units:

- Glucose: **mg/dL**
- Insulin: **μU/mL**

Required OGTT time points: **0, 30, 60, 90, 120 min**.
""")

with st.expander("Formula details", expanded=False):
    st.markdown("""
### HIRI
HIRI is calculated as:

\n`HIRI = AUC_glucose_0_30 × AUC_insulin_0_30`

AUC is calculated by the trapezoidal rule between 0 and 30 min.

### MISI
MISI is calculated from the glucose decay from peak to nadir during OGTT:

\n`MISI = glucose decay rate / mean insulin`

This app outputs:

- `MISI_positive`: positive value using `(G_peak - G_nadir) / time_difference / mean_insulin`
- `MISI_signed_slope`: signed slope version using `(G_nadir - G_peak) / time_difference / mean_insulin`

If glucose does not decline after the peak, MISI is set to missing.

### Matsuda index

\n`Matsuda index = 10000 / sqrt(G0 × I0 × mean_G × mean_I)`

Glucose is in mg/dL and insulin is in μU/mL.
""")


def trapezoid_auc(y0: float, y1: float, t0: float = 0.0, t1: float = 30.0) -> float:
    return (y0 + y1) / 2.0 * (t1 - t0)


def calc_one(row: pd.Series) -> pd.Series:
    g = np.array([row.get(c, np.nan) for c in G_COLS], dtype=float)
    i = np.array([row.get(c, np.nan) for c in I_COLS], dtype=float)
    t = np.array(TIMEPOINTS, dtype=float)

    out = {}

    # Missing check
    out["n_missing_G"] = int(np.isnan(g).sum())
    out["n_missing_I"] = int(np.isnan(i).sum())

    # HIRI: glucose AUC 0-30 × insulin AUC 0-30
    if not (np.isnan(g[0]) or np.isnan(g[1]) or np.isnan(i[0]) or np.isnan(i[1])):
        auc_g_0_30 = trapezoid_auc(g[0], g[1], 0, 30)
        auc_i_0_30 = trapezoid_auc(i[0], i[1], 0, 30)
        out["AUC_G_0_30"] = auc_g_0_30
        out["AUC_I_0_30"] = auc_i_0_30
        out["HIRI"] = auc_g_0_30 * auc_i_0_30
    else:
        out["AUC_G_0_30"] = np.nan
        out["AUC_I_0_30"] = np.nan
        out["HIRI"] = np.nan

    # Matsuda index
    if np.all(np.isfinite(g)) and np.all(np.isfinite(i)) and g[0] > 0 and i[0] > 0 and np.nanmean(g) > 0 and np.nanmean(i) > 0:
        mean_g = float(np.nanmean(g))
        mean_i = float(np.nanmean(i))
        out["Mean_G_0_120"] = mean_g
        out["Mean_I_0_120"] = mean_i
        out["Matsuda_index"] = 10000.0 / np.sqrt(g[0] * i[0] * mean_g * mean_i)
    else:
        out["Mean_G_0_120"] = float(np.nanmean(g)) if np.any(np.isfinite(g)) else np.nan
        out["Mean_I_0_120"] = float(np.nanmean(i)) if np.any(np.isfinite(i)) else np.nan
        out["Matsuda_index"] = np.nan

    # MISI: glucose decay from peak to nadir after the peak, divided by mean insulin
    if np.all(np.isfinite(g)) and np.all(np.isfinite(i)) and np.nanmean(i) > 0:
        peak_idx = int(np.nanargmax(g))
        post_g = g[peak_idx:]
        post_t = t[peak_idx:]
        nadir_relative_idx = int(np.nanargmin(post_g))
        nadir_idx = peak_idx + nadir_relative_idx

        g_peak = float(g[peak_idx])
        t_peak = float(t[peak_idx])
        g_nadir = float(g[nadir_idx])
        t_nadir = float(t[nadir_idx])
        mean_i = float(np.nanmean(i))

        out["G_peak"] = g_peak
        out["T_peak"] = t_peak
        out["G_nadir_after_peak"] = g_nadir
        out["T_nadir_after_peak"] = t_nadir

        if t_nadir > t_peak and g_peak > g_nadir:
            glucose_decay_rate = (g_peak - g_nadir) / (t_nadir - t_peak)
            signed_slope = (g_nadir - g_peak) / (t_nadir - t_peak)
            out["Glucose_decay_rate"] = glucose_decay_rate
            out["MISI_positive"] = glucose_decay_rate / mean_i
            out["MISI_signed_slope"] = signed_slope / mean_i
            out["MISI_status"] = "calculated"
        else:
            out["Glucose_decay_rate"] = np.nan
            out["MISI_positive"] = np.nan
            out["MISI_signed_slope"] = np.nan
            out["MISI_status"] = "not_calculated_no_post_peak_decline"
    else:
        out["G_peak"] = np.nan
        out["T_peak"] = np.nan
        out["G_nadir_after_peak"] = np.nan
        out["T_nadir_after_peak"] = np.nan
        out["Glucose_decay_rate"] = np.nan
        out["MISI_positive"] = np.nan
        out["MISI_signed_slope"] = np.nan
        out["MISI_status"] = "not_calculated_missing_or_invalid_data"

    return pd.Series(out)


def calculate_indices(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in G_COLS + I_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    result = df.apply(calc_one, axis=1)
    return pd.concat([df, result], axis=1)


def to_excel_bytes(df: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="OGTT_IR_results")
    return output.getvalue()


def template_bytes() -> bytes:
    template = pd.DataFrame({
        "ID": ["case_1", "case_2"],
        "G0": [90, 105],
        "G30": [150, 180],
        "G60": [170, 210],
        "G90": [140, 190],
        "G120": [110, 160],
        "I0": [6, 12],
        "I30": [45, 70],
        "I60": [60, 95],
        "I90": [45, 85],
        "I120": [25, 60],
    })
    return to_excel_bytes(template)


st.header("Single-case calculation")
col1, col2 = st.columns(2)
with col1:
    st.subheader("Glucose, mg/dL")
    single_g = {f"G{tp}": st.number_input(f"G{tp}", value=float(v), step=1.0) for tp, v in zip(TIMEPOINTS, [90, 150, 170, 140, 110])}
with col2:
    st.subheader("Insulin, μU/mL")
    single_i = {f"I{tp}": st.number_input(f"I{tp}", value=float(v), step=1.0) for tp, v in zip(TIMEPOINTS, [6, 45, 60, 45, 25])}

single_df = pd.DataFrame([{**{"ID": "single_case"}, **single_g, **single_i}])
single_result = calculate_indices(single_df)

st.subheader("Single-case result")
st.dataframe(single_result[[
    "ID", "HIRI", "MISI_positive", "MISI_signed_slope", "Matsuda_index",
    "G_peak", "T_peak", "G_nadir_after_peak", "T_nadir_after_peak", "MISI_status"
]], use_container_width=True)

st.header("Batch calculation from Excel")
st.download_button(
    label="Download Excel input template",
    data=template_bytes(),
    file_name="OGTT_IR_input_template.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)

uploaded_file = st.file_uploader("Upload Excel file", type=["xlsx"])

if uploaded_file is not None:
    df = pd.read_excel(uploaded_file)
    missing = [c for c in REQUIRED_COLS if c not in df.columns]
    if missing:
        st.error(f"Missing required columns: {missing}")
        st.info(f"Required columns: {REQUIRED_COLS}")
    else:
        result_df = calculate_indices(df)
        st.subheader("Batch result")
        st.dataframe(result_df, use_container_width=True)

        st.download_button(
            label="Download result Excel",
            data=to_excel_bytes(result_df),
            file_name="OGTT_IR_results.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

st.markdown("---")
st.markdown("""
### References

- Abdul-Ghani MA, Matsuda M, Balas B, DeFronzo RA. Muscle and liver insulin resistance indexes derived from the oral glucose tolerance test. *Diabetes Care*. 2007;30(1):89–94.
- Matsuda M, DeFronzo RA. Insulin sensitivity indices obtained from oral glucose tolerance testing: comparison with the euglycemic insulin clamp. *Diabetes Care*. 1999;22(9):1462–1470.
""")
