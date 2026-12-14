"""验签 4：evanescent 衰减常数（最贴近 SFS 的物理核心）。

P < lambda 时 m=1 级是 evanescent，必须在光栅后按
    alpha = sqrt(k1^2 - k0^2)
指数衰减。用 m=1 / m=0 的幅度比做拟合，消掉源的起伏。
"""
import numpy as np
import meep as mp

from checks.lib.meep_checks import get_ez_xy, profile_at_x, spectrum_y, amp_at


def run():
    lam = 2.0
    fcen = 1.0 / lam
    P = 1.2                       # P < lambda -> m=1 为 evanescent
    sx, sy, dpml = 6.0, P, 1.5
    resolution = 160
    t_gr, n_gr = 0.6, 2.5
    src_x = -2.0

    geometry = [mp.Block(size=mp.Vector3(t_gr, P / 2, 0),
                         center=mp.Vector3(0, P / 4, 0),
                         material=mp.Medium(index=n_gr))]
    sim = mp.Simulation(
        cell_size=mp.Vector3(sx, sy),
        resolution=resolution,
        geometry=geometry,
        boundary_layers=[mp.PML(dpml, direction=mp.X)],
        sources=[mp.Source(mp.ContinuousSource(fcen), component=mp.Ez,
                           center=mp.Vector3(src_x),
                           size=mp.Vector3(0, sy))],
    )
    sim.run(until=400)

    ez = get_ez_xy(sim, sx, sy, resolution)
    dy = sy / ez.shape[1]

    k1 = 2 * np.pi / P
    k0 = 2 * np.pi * fcen
    alpha_expect = float(np.sqrt(k1 ** 2 - k0 ** 2))

    xs = np.arange(0.20, 0.70, 0.02)
    profs = np.stack([profile_at_x(ez, x, sx, resolution) for x in xs])
    ky, amp = spectrum_y(profs, dy)

    a1 = np.array([amp_at(ky, amp[i], k1, tol=0.12) for i in range(len(xs))])
    a0 = np.array([amp_at(ky, amp[i], 0.0, tol=1.0) for i in range(len(xs))])

    ratio = a1 / np.maximum(a0, 1e-30)
    good = ratio > 1e-6

    if good.sum() < 4:
        return {"name": "evanescent_decay", "passed": False,
                "metric": {"n_valid_points": int(good.sum()),
                           "ratio_profile": [round(float(v), 6) for v in ratio]},
                "tolerance": 0.10,
                "detail": "亚波长级次谱幅过小，无法拟合衰减"}

    slope, _ = np.polyfit(xs[good], np.log(ratio[good]), 1)
    alpha = float(-slope)
    rel_err = abs(alpha - alpha_expect) / alpha_expect

    return {
        "name": "evanescent_decay",
        "passed": bool(alpha > 1e-6 and rel_err < 0.10),
        "metric": {
            "P_over_lambda": round(P / lam, 3),
            "k1_over_k0": round(k1 / k0, 3),
            "alpha_measured": round(alpha, 3),
            "alpha_expected": round(alpha_expect, 3),
            "rel_err": round(rel_err, 4),
            "n_valid_points": int(good.sum()),
            "ratio_profile": [round(float(v), 6) for v in ratio],
            "xs": [round(float(v), 3) for v in xs],
        },
        "tolerance": 0.10,
    }
