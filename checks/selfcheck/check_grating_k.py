"""验签 3：光栅衍射级次的 k 空间记账。

周期 P > lambda 时 m=1 级必须传播，且落点 k_y = 2*pi/P。
整条 SFS 链都建立在"k 平移"这件事上，这一关直接验证记账方式。
"""
import numpy as np
import meep as mp

from checks.lib.meep_checks import get_ez_xy, profile_at_x, spectrum_y, amp_at


def run():
    lam = 2.0
    fcen = 1.0 / lam
    P = 3.0                     # P > lambda -> m=1 传播
    sx, sy, dpml = 12.0, P, 2.0
    resolution = 64
    t_gr, n_gr = 0.6, 2.5
    src_x = -4.0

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

    prof = profile_at_x(ez, 1.5, sx, resolution)
    ky, amp = spectrum_y(prof, dy)

    a0 = amp_at(ky, amp[0], 0.0, tol=1.0)
    k1 = 2 * np.pi / P
    a1 = amp_at(ky, amp[0], k1, tol=0.15)

    k0 = 2 * np.pi * fcen
    ratio = a1 / a0 if a0 > 0 else 0.0
    propagating = k1 < k0

    return {
        "name": "grating_k",
        "passed": bool(propagating and ratio > 0.02),
        "metric": {
            "P_over_lambda": round(P / lam, 3),
            "k1_over_k0": round(k1 / k0, 3),
            "amp_m0": round(a0, 5),
            "amp_m1": round(a1, 5),
            "ratio_m1_m0": round(ratio, 5),
            "array_shape": list(ez.shape),
        },
        "tolerance": 0.02,
    }
