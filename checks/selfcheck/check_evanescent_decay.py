"""验签 4：evanescent 衰减常数（最贴近 SFS 的物理核心）。

P < lambda 时 m=1 级是 evanescent，必须在光栅后按
    alpha = sqrt(k1^2 - k0^2)
指数衰减：对若干 x 处的 y 剖面做傅里叶分解，取 m=1 级幅度，拟合 ln(a1) 的斜率。

三处必须这么写（改前实测 alpha=-2.083，符号都反了，见 DEVIATIONS.md D5）：
- 源不能落在 x-PML 里（改前源在 [-3,-1.5] 的 PML 内）；
- y 必须显式周期（k_point=0），源铺满一格，只激发 k_y=0 平面波；
- 拟合区必须在光栅之外，且用 a1 的绝对值，不能除以 a0——
  x>0 区域的 a0 是入射与反射叠加的驻波，随 x 振荡，不能当归一化参考。
"""
import numpy as np
import meep as mp

from checks.lib.meep_checks import spectrum_y, amp_at


def run():
    lam = 2.0
    fcen = 1.0 / lam
    P = 1.2                       # P < lambda -> m=1 为 evanescent
    sx, dpml = 12.0, 1.0
    resolution = 100
    t_gr, n_gr = 0.30, 2.5
    src_x = -3.0
    xs = np.round(np.arange(0.30, 1.35, 0.05), 4)

    geom = [mp.Block(size=mp.Vector3(t_gr, P / 2, 0),
                     center=mp.Vector3(0, P / 4, 0),
                     material=mp.Medium(index=n_gr))]
    sim = mp.Simulation(
        cell_size=mp.Vector3(sx, P),
        resolution=resolution,
        geometry=geom,
        k_point=mp.Vector3(0, 0, 0),
        boundary_layers=[mp.PML(dpml, direction=mp.X)],
        sources=[mp.Source(mp.GaussianSource(fcen, fwidth=0.1), component=mp.Ez,
                           center=mp.Vector3(src_x, 0),
                           size=mp.Vector3(0, P))],
    )
    dfts = [sim.add_dft_fields([mp.Ez], fcen, 0, 1,
                               center=mp.Vector3(x, 0), size=mp.Vector3(0, P))
            for x in xs]
    sim.run(until=150)

    profs = np.stack([np.asarray(sim.get_dft_array(d, mp.Ez, 0), dtype=complex).ravel()
                      for d in dfts])
    dy = P / profs.shape[1]

    k1 = 2 * np.pi / P
    k0 = 2 * np.pi * fcen
    alpha_expect = float(np.sqrt(k1 ** 2 - k0 ** 2))

    ky, amp = spectrum_y(profs, dy)
    a1 = np.array([amp_at(ky, amp[i], k1, tol=0.12) for i in range(len(xs))])
    a0 = np.array([amp_at(ky, amp[i], 0.0, tol=1.0) for i in range(len(xs))])

    good = a1 > 0
    if good.sum() < 4:
        return {"name": "evanescent_decay", "passed": False,
                "metric": {"n_valid_points": int(good.sum()),
                           "a1_profile": [float(v) for v in a1]},
                "tolerance": 0.10,
                "detail": "亚波长级次谱幅为零，无法拟合衰减"}

    slope, intercept = np.polyfit(xs[good], np.log(a1[good]), 1)
    alpha = float(-slope)

    logfit = slope * xs[good] + intercept
    fit_err = float(np.abs(np.log(a1[good]) - logfit).max())

    rel_err = abs(alpha - alpha_expect) / alpha_expect

    return {
        "name": "evanescent_decay",
        "passed": bool(alpha > 1e-6 and rel_err < 0.10 and fit_err < 0.05),
        "metric": {
            "P_over_lambda": round(P / lam, 3),
            "k1_over_k0": round(k1 / k0, 3),
            "alpha_measured": round(alpha, 3),
            "alpha_expected": round(alpha_expect, 3),
            "rel_err": round(rel_err, 4),
            "fit_log_err": round(fit_err, 4),
            "n_valid_points": int(good.sum()),
            "a0_mean": round(float(a0.mean()), 4),
            "a1_profile": [round(float(v), 5) for v in a1],
            "xs": [round(float(v), 2) for v in xs],
        },
        "tolerance": 0.10,
    }
