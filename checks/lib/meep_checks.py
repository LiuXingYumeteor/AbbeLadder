"""自检共用的 MEEP 工具。

约定：
- 所有长度以 a 为单位（MEEP 归一化单位），频率 f 满足 lambda = 1/f。
- MEEP 的 get_array 返回 **(nx, ny)** 轴序（已在 1.36 上实测确认）。
- MEEP 1.36 的 1D 网格只接受 Ex，而 1D 里 Ex 是纵场、不传播，因此统一用
  "y 方向周期 + x 方向 PML" 的 2D 平面波等效写法。
  **必须显式给 k_point=0**：MEEP 在没有 PML 的方向上默认不是周期边界，
  铺满整格的源两端会被压低成锥形，辐射出非零 k_y，斜入射分量反射率更高。
  实测 n=2.45 时该缺陷让 R 系统性偏高 15.8%（见 DEVIATIONS.md D4）。

meep 延迟导入：纯数值函数不依赖求解器，可单独做单元测试。
"""
import numpy as np


# ---------------------------------------------------------------- 场取样

def get_ez_xy(sim, sx, sy, resolution):
    """取 Ez 并规整为 (nx, ny)。轴序对不上就报错，不要静默猜测。"""
    import meep as mp

    ez = np.asarray(sim.get_array(component=mp.Ez))
    nx = int(round(sx * resolution))
    ny = int(round(sy * resolution))
    if ez.shape == (nx, ny):
        return ez
    if ez.shape == (ny, nx):
        return ez.T
    raise RuntimeError(f"unexpected get_array shape {ez.shape}, expected ({nx},{ny})")


def profile_at_x(ez_xy, x, sx, resolution):
    """在给定 x 处取一条 y 剖面。"""
    ix = int(round((x + sx / 2.0) * resolution))
    ix = min(max(ix, 0), ez_xy.shape[0] - 1)
    return ez_xy[ix, :]


# ---------------------------------------------------------------- 谱分析

def spectrum_y(profiles, dy):
    """profiles: (n, ny)，每行一条 y 剖面。返回 (ky, amp)，amp 形状 (n, ny)。

    不做去均值：m=0（入射波）本身就是要用的参考项，
    去掉它会把所有"相对 m=1"的量算成无穷大。
    """
    profiles = np.atleast_2d(profiles)
    spec = np.fft.fft(profiles, axis=1)
    ky = 2.0 * np.pi * np.fft.fftfreq(profiles.shape[1], dy)
    return ky, np.abs(spec)


def amp_at(ky, amp_row, k_target, tol=0.15):
    """在 k_target 附近取最大谱幅。"""
    m = np.abs(ky - k_target) <= tol * max(abs(k_target), 1e-12)
    if not m.any():
        return 0.0
    return float(np.asarray(amp_row)[m].max())


# ---------------------------------------------------------------- 物理量测量

def measure_fresnel_flux(resolution=50, n2=2.45, fcen=0.5, df=0.5):
    """两趟通量法测半空间正入射反射率。

        R = 1 - P_net / P_inc

    真空趟给出入射通量 P_inc（左侧监视面只看得到入射波），介质趟给出净通量
    P_net = P_inc - P_refl（回程波与入射波反向，通量相减）。不需要能流符号
    约定，只要求两趟的源与监视面完全一致。

    几何要点（实测，见 DEVIATIONS.md D4）：
    - y 方向必须周期性（k_point=0），源铺满整个 y，只激发 k_y=0 平面波。
      没有 k_point 时源两端被压低，斜分量使 R 偏高 15.8%。
    - 监视面放在源与界面之间，两侧 1.5a，避开近场。
    - 介质延伸进右侧 PML 不影响结果（留 0/2/4a 真空隙结果完全一致），
      说明不是 PML 反射。
    """
    import meep as mp

    sx, sy, dpml = 24.0, 4.0, 1.0
    src_x, mon_x, until = -3.0, -1.5, 24.0

    def one_run(slab):
        geo = []
        if slab:
            geo = [mp.Block(size=mp.Vector3(sx / 2, mp.inf, 0),
                            center=mp.Vector3(sx / 4, 0, 0),
                            material=mp.Medium(index=n2))]
        sim = mp.Simulation(
            cell_size=mp.Vector3(sx, sy),
            resolution=resolution,
            geometry=geo,
            k_point=mp.Vector3(0, 0, 0),
            boundary_layers=[mp.PML(dpml, direction=mp.X)],
            sources=[mp.Source(mp.GaussianSource(fcen, fwidth=df), component=mp.Ez,
                               center=mp.Vector3(src_x, 0),
                               size=mp.Vector3(0, sy))],
        )
        fl = sim.add_flux(fcen, 0, 1, mp.FluxRegion(center=mp.Vector3(mon_x, 0),
                                                    size=mp.Vector3(0, sy)))
        sim.run(until=until)
        return float(mp.get_fluxes(fl)[0])

    p_inc = one_run(False)
    p_net = one_run(True)

    R = 1.0 - p_net / p_inc
    R_analytic = float(((1.0 - n2) / (1.0 + n2)) ** 2)
    return R, R_analytic, p_inc, p_net
