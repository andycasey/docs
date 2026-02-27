import marimo

__generated_with = "0.10.0"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo
    import altair as alt
    import numpy as np
    import pandas as pd
    return alt, mo, np, pd


@app.cell
def _(np, pd):
    # Generate fake spectrum data: a stellar spectrum with absorption lines
    np.random.seed(42)
    n_points = 500
    wavelength = np.linspace(3800, 7200, n_points)  # Angstroms

    # Continuum: blackbody-ish shape
    continuum = 1.0 * np.exp(-0.5 * ((wavelength - 5500) / 2000) ** 2)

    # Add some absorption lines at known wavelengths
    lines = [
        {"center": 3933.7, "depth": 0.6, "width": 3.0, "name": "Ca II K", "element": "Calcium"},
        {"center": 3968.5, "depth": 0.5, "width": 3.0, "name": "Ca II H", "element": "Calcium"},
        {"center": 4101.7, "depth": 0.3, "width": 2.5, "name": "H-delta", "element": "Hydrogen"},
        {"center": 4340.5, "depth": 0.35, "width": 2.5, "name": "H-gamma", "element": "Hydrogen"},
        {"center": 4861.3, "depth": 0.4, "width": 3.0, "name": "H-beta", "element": "Hydrogen"},
        {"center": 5167.3, "depth": 0.25, "width": 2.0, "name": "Mg I b", "element": "Magnesium"},
        {"center": 5172.7, "depth": 0.28, "width": 2.0, "name": "Mg I b", "element": "Magnesium"},
        {"center": 5183.6, "depth": 0.30, "width": 2.0, "name": "Mg I b", "element": "Magnesium"},
        {"center": 5893.0, "depth": 0.55, "width": 3.5, "name": "Na I D", "element": "Sodium"},
        {"center": 6562.8, "depth": 0.45, "width": 3.5, "name": "H-alpha", "element": "Hydrogen"},
    ]

    flux = continuum.copy()
    line_name = [""] * n_points
    element = [""] * n_points
    is_line = [False] * n_points

    for line in lines:
        absorption = line["depth"] * np.exp(
            -0.5 * ((wavelength - line["center"]) / line["width"]) ** 2
        )
        flux -= absorption
        # Tag points near the line center
        mask = np.abs(wavelength - line["center"]) < line["width"] * 3
        for i in np.where(mask)[0]:
            line_name[i] = line["name"]
            element[i] = line["element"]
            is_line[i] = True

    # Add noise
    noise = np.random.normal(0, 0.01, n_points)
    flux += noise
    snr = continuum / 0.01  # approximate SNR

    df = pd.DataFrame({
        "wavelength_A": np.round(wavelength, 2),
        "flux": np.round(flux, 5),
        "continuum": np.round(continuum, 5),
        "snr": np.round(snr, 1),
        "line_name": line_name,
        "element": element,
        "is_absorption_line": is_line,
    })
    return df, lines


@app.cell
def _(alt, df, mo):
    # Point selection: nearest=True snaps to closest data point on click
    click = alt.selection_point(
        on="click",
        fields=["wavelength_A"],
        nearest=True,
        empty=False,
    )

    base = alt.Chart(df).encode(
        x=alt.X("wavelength_A:Q", title="Wavelength (Å)", scale=alt.Scale(zero=False)),
        y=alt.Y("flux:Q", title="Flux (normalized)"),
    )

    # The spectrum line
    spectrum_line = base.mark_line(color="#4C78A8", strokeWidth=1.5)

    # Invisible points to capture clicks (nearest Voronoi)
    invisible_points = (
        base.mark_circle(size=10, opacity=0)
        .add_params(click)
    )

    # Visible marker for the selected point
    selected_marker = (
        base.mark_circle(size=120, color="#E45756", strokeWidth=2)
        .transform_filter(click)
    )

    # Vertical rule at selected wavelength
    rule = (
        alt.Chart(df)
        .mark_rule(color="#E45756", strokeDash=[4, 4], opacity=0.7)
        .encode(x="wavelength_A:Q")
        .transform_filter(click)
    )

    chart = mo.ui.altair_chart(
        (spectrum_line + invisible_points + selected_marker + rule).properties(
            width=700,
            height=300,
            title="Click anywhere on the spectrum to inspect",
        ),
        chart_selection=False,
        legend_selection=False,
    )
    chart
    return chart,


@app.cell
def _(chart, mo):
    selected = chart.value

    if len(selected) == 0:
        mo.output.replace(
            mo.callout(
                mo.md("**Click on the spectrum above** to see metadata for that point."),
                kind="info",
            )
        )
    else:
        row = selected.iloc[0]
        wl = row["wavelength_A"]
        fl = row["flux"]
        snr_val = row["snr"]
        name = row["line_name"]
        elem = row["element"]
        is_line = row["is_absorption_line"]

        if is_line:
            line_info = mo.md(
                f"**Absorption line:** {name}\n\n"
                f"**Element:** {elem}"
            )
            kind = "warn"
        else:
            line_info = mo.md("*Continuum region — no absorption line here*")
            kind = "success"

        mo.output.replace(
            mo.callout(
                mo.vstack([
                    mo.md(
                        f"| Property | Value |\n"
                        f"|---|---|\n"
                        f"| **Wavelength** | {wl:.2f} Å |\n"
                        f"| **Flux** | {fl:.5f} |\n"
                        f"| **SNR** | {snr_val:.1f} |\n"
                    ),
                    line_info,
                ]),
                kind=kind,
            )
        )
    return


if __name__ == "__main__":
    app.run()
