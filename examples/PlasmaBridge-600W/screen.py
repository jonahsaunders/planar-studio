"""Offline concept arithmetic. No device model, construction files or hardware I/O.

Run with Python 3.10+ from any folder. The default checks the committed outputs.
Use --write after a deliberate change to the documented assumptions.
"""
import argparse
import csv
import io
import json
from math import hypot, isclose, sqrt
from pathlib import Path

HERE = Path(__file__).resolve().parent
R4 = HERE.parent / "PlasmaBridge-R4" / "magnetics"
AC, PF, SUPPLY, AUX, SOURCE_W = 120., .98, 48., 10., 753.6
LINK, PORT, STEP_UP, STEP_DOWN, AC_DC = 280., 240., .95, .95, .90
DUTY = 1 - SUPPLY / LINK

# Nominal EELP 43 illustration. See README for TDK sources and operating limits.
AL = 355e-9
DEPTH, WINDOW = 27.9e-3, (35.4e-3 - 8.1e-3) / 2
LAYERS, FOIL, RHO20 = 4, 70e-6, 1.724e-8
TURN_COUNTS = (12, 16)  # hypothetical turn counts, no winding has been routed


def require(condition, why):
    if not condition:
        raise ValueError(why)


def close(a, b):
    require(isclose(a, b, rel_tol=1e-9, abs_tol=1e-10), f"{a} differs from {b}")


def power(watts, eta_boost=STEP_UP, eta_buck=STEP_DOWN):
    """Output is DC port power. The 10 W auxiliary branch bypasses both DC stages."""
    require(watts > 0 and 0 < eta_boost <= 1 and 0 < eta_buck <= 1,
            "Invalid power or efficiency")
    link = watts / eta_buck
    dc = link / eta_boost + AUX
    wall = dc / AC_DC
    phase = (dc - AUX) / (2 * SUPPLY)
    losses = (wall - dc, dc - AUX - link, link - watts)
    close(wall, watts + sum(losses) + AUX)
    return dict(output_W=watts, boost_eff=eta_boost, buck_eff=eta_buck,
                port_A=watts / PORT, supply_W=dc, supply_A=dc / SUPPLY,
                capacity_before_derating_W=SOURCE_W - dc, phase_dc_A=phase,
                input_W=wall, input_rms_A=wall / (AC * PF), total_overhead_W=wall - watts,
                ac_dc_loss_W=losses[0], boost_loss_W=losses[1], buck_loss_W=losses[2])


def copper_floor(turns):
    """Straight passages only, zero clearance, uniform use of all four layers."""
    return RHO20 * 2 * DEPTH * turns**2 / (LAYERS * FOIL * WINDOW)


def triangle(t, duty):
    """Peak-to-peak value 1 with zero mean and t measured in periods."""
    t %= 1.
    return (t / duty if t < duty else (1 - t) / (1 - duty)) - .5


def combined_ratio(duty):
    # Sum two equal triangular currents offset by half a switching period.
    require(0 < duty < 1, "Duty outside open interval")
    formula = abs(2 * duty - 1) / max(duty, 1 - duty)
    # The extrema of a piecewise linear sum occur at its slope changes.
    events = (0., .5, duty, (duty + .5) % 1.)
    actual = [triangle(t, duty) + triangle(t + .5, duty) for t in events]
    close(max(actual) - min(actual), formula)
    return formula


def magnetic(turns, khz, retention=1., imbalance=0.):
    """Illustrative CCM only. Positive imbalance is the hotter phase's DC excess."""
    require(khz > 0 and turns > 0 and 0 < retention <= 1 and 0 <= imbalance < 1, "Inputs")
    current = power(600)['phase_dc_A']
    avg = current * (1 + imbalance)
    inductance = AL * turns**2 * retention
    ripple = SUPPLY * DUTY / (khz * 1e3 * inductance)
    close(ripple, (LINK - SUPPLY) * (1 - DUTY) / (khz * 1e3 * inductance))
    require(current * (1 - imbalance) > ripple / 2, "Outside continuous conduction")
    peak = avg + ripple / 2
    floor = copper_floor(turns)
    # No cancellation credit when the two phases are stressed unequally.
    aggregate = combined_ratio(DUTY) * ripple if imbalance == 0. and retention == 1. else ""
    return dict(turns=turns, phase_kHz=khz, L_fraction=retention, dc_excess=imbalance,
                L_uH=inductance * 1e6, phase_average_A=avg, phase_pp_A=ripple,
                phase_ripple_pct=100 * ripple / avg, phase_peak_A=peak,
                phase_rms_A=sqrt(avg**2 + ripple**2 / 12), input_sum_pp_A=aggregate,
                peak_energy_mJ=.5 * inductance * peak**2 * 1000,
                straight_R20_min_mohm=floor * 1000, straight_dc_min_W=avg**2 * floor)


def inherited():
    """Independently sum the archived primary segments. This is a rejection test."""
    prior = json.loads((R4 / "planars.json").read_text())["T321"]["P"]
    with (R4 / "planars.csv").open(newline="", encoding="utf-8-sig") as f:
        traces = [r for r in csv.DictReader(f) if r["Ref"] == "T321" and r["Winding"] == "P"]
    length = sum(hypot(float(s["X2"]) - float(s["X1"]),
                       float(s["Y2"]) - float(s["Y1"])) for s in traces)
    require(len(traces) == 144 and abs(length - prior["mm"]) < .01 and
            all(float(s["Width"]) == .34 for s in traces) and prior["parallel_paths"] == 1,
            "T321 reference changed")
    ohms = RHO20 * length * 1e-3 / (.34e-3 * FOIL)
    require(abs(ohms - prior["copper_20C_ohm"]) < .001, "Legacy resistance mismatch")
    return prior["copper_20C_ohm"] * power(600)["phase_dc_A"]**2


def table(data):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(data[0]), lineterminator="\n")
    writer.writeheader()
    for row in data:
        writer.writerow({k: round(v, 6) if isinstance(v, float) else v for k, v in row.items()})
    return buf.getvalue()


def verify():
    for percent in range(1, 100):
        combined_ratio(percent / 100)
    close(combined_ratio(.5), 0.)
    close(combined_ratio(DUTY), 23 / 29)
    close(copper_floor(16) / copper_floor(12), (16 / 12)**2)
    close(power(600)["port_A"], 2.5)
    close(magnetic(16, 200)["L_uH"], 90.88)
    require(power(600)["capacity_before_derating_W"] > 0 and
            power(600, .89, .89)["capacity_before_derating_W"] < 0, "Margin sign")
    require(inherited() > power(600)["boost_loss_W"], "Recheck T321 conclusion")
    require(sqrt(600 * 270) > 325 > LINK > PORT, "Voltage comparison changed")
    require(0 < power(600)["phase_dc_A"] < magnetic(12, 300)["phase_peak_A"], "Peak")
    require(magnetic(12, 300, .9, .1)['input_sum_pp_A'] == "", "Mismatch credit")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Refresh the two research CSVs")
    args = parser.parse_args()
    verify()
    supply = [power(w) for w in (300, 450, 600)] + [power(600, e, e) for e in (.90, .89)]
    magnetic_cases = [magnetic(n, f, r, i) for r, i in ((1., 0.), (.90, .10))
                      for n in TURN_COUNTS for f in (100, 200, 300)]
    for name, cases in (("power.csv", supply), ("magnetics.csv", magnetic_cases)):
        path = HERE / name
        result = table(cases)
        if args.write:
            path.write_text(result, encoding="utf-8")
        else:
            require(path.read_text(encoding="utf-8") == result, f"Stale {name}")
    print(f"Five budgets, twelve magnetic cases. T321 DC comparison {inherited():.2f} W.")
    print("Concept calculations only. No hardware qualification.")


if __name__ == "__main__":
    main()
