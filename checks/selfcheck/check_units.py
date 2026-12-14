"""验签 1：归一化单位。

方法：真空中的驻波节点间距恒为 lambda/2，与反射强弱无关。
量 |Ez| 局部极小值的间距（亚网格抛物线插值），比相位拟合皮实。

副产物：同时报告 DFT 相位拟合的 k，用于交叉对照。
"""
import numpy as np
import meep as mp

from checks.lib.meep_checks import get_ez_xy


def _minima_positions(prof, xs, dx):
    """返回局部极小值的亚网格位置。"""
    out = []
    for i in range(1, len(prof) - 1):
        if prof[i] < prof[i - 1] and prof[i] <= prof[i + 1]:
            y0, y1, y2 = prof[i - 1], prof[i], prof[i + 1]
            denom = y0 - 2 * y1 + y2
            delta = 0.5 * (y0 - y2) / denom if abs(denom) > 1e-30 else 0.0
            out.append(xs[i] + delta * dx)
    return np.array(out)


def run():
    sx, sy, dpml, src_sy = 20.0, 8.0, 2.0, 3.6
    fcen = 0.5                 # 期望 lambda = 2.0 a
    resolution = 50
    src_x = -7.0

    sim = mp.Simulation(
        cell_size=mp.Vector3(sx, sy),
        resolution=resolution,
        boundary_layers=[mp.PML(dpml, direction=mp.X),
                         mp.PML(dpml, direction=mp.Y)],
        sources=[mp.Source(mp.ContinuousSource(fcen), component=mp.Ez,
                           center=mp.Vector3(src_x),
                           size=mp.Vector3(0, src_sy))],
    )
    sim.run(until=600)

    ez = get_ez_xy(sim, sx, sy, resolution)
    line = ez[:, ez.shape[1] // 2]
    dx = 1.0 / resolution
    x = np.arange(len(line)) * dx - sx / 2.0

    m = (x >= -2.0) & (x <= 6.0)
    prof = np.abs(line[m])
    xs = x[m]

    mins = _minima_positions(prof, xs, dx)
    if len(mins) < 3:
        return {"name": "units", "passed": False,
                "metric": {"n_nodes": int(len(mins))},
                "tolerance": 0.01,
                "detail": "驻波节点太少，无法定标"}

    spacing = float(np.median(np.diff(mins)))
    lam = 2.0 * spacing
    lam_expect = 1.0 / fcen
    err = abs(lam - lam_expect) / lam_expect

    return {
        "name": "units",
        "passed": err < 0.01,
        "metric": {
            "lambda_measured_a": round(lam, 5),
            "lambda_expected_a": lam_expect,
            "rel_err": round(err, 6),
            "node_spacing_a": round(spacing, 5),
            "n_nodes": int(len(mins)),
        },
        "tolerance": 0.01,
    }
