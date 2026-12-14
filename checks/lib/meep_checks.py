"""自检共用的 MEEP 工具。

约定：
- 所有长度以 a 为单位（MEEP 归一化单位），频率 f 满足 lambda = 1/f。
- MEEP 的 get_array 返回 **(nx, ny)** 轴序（已在 1.36 上实测确认）。
- MEEP 1.36 的 1D 求解器不接受 Ez，因此统一用
  "y 方向周期 + x 方向 PML" 的 2D 平面波等效写法。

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

def measure_fresnel_vswr(resolution=50, n2=2.45, fcen=0.5):
    """驻波比法测半空间正入射反射率。

        R = ((|E_w|max - |E_w|min) / (|E_w|max + |E_w|min))^2

    其中 |E_w| 是 **fcen 处的复振幅包络**（DFT 场），不是瞬时快照。
    这一点是硬约束：单张快照里行波的 |Ez| 本来就沿 x 从 0 振到 A，
    极小值恒为 0，用快照算比值会永远得到 R≈1（实测真空也报 0.97）。

    几何要点（实测得出）：
    - y 方向也要加 PML，且源只铺 PML 之间的内部区域，
      否则源两端落在周期边界上会激发非零 k_y 模式。
    """
    import meep as mp

    sx, sy, dpml, src_sy = 20.0, 8.0, 2.0, 3.6
    src_x = -7.0
    x_c, x_w = -3.0, 4.6          # 覆盖 x in [-5.3, -0.7]：离源 1.7a，避开近场

    sim = mp.Simulation(
        cell_size=mp.Vector3(sx, sy),
        resolution=resolution,
        geometry=[mp.Block(size=mp.Vector3(10.0, mp.inf, 0),
                           center=mp.Vector3(5.0),
                           material=mp.Medium(index=n2))],
        boundary_layers=[mp.PML(dpml, direction=mp.X),
                         mp.PML(dpml, direction=mp.Y)],
        sources=[mp.Source(mp.ContinuousSource(fcen), component=mp.Ez,
                           center=mp.Vector3(src_x),
                           size=mp.Vector3(0, src_sy))],
    )
    dft = sim.add_dft_fields([mp.Ez], fcen, 0, 1,
                             center=mp.Vector3(x_c),
                             size=mp.Vector3(x_w, 0))
    sim.run(until=250)

    env = np.abs(np.asarray(sim.get_dft_array(dft, mp.Ez, 0)).ravel())
    vmax, vmin = float(env.max()), float(env.min())

    R = ((vmax - vmin) / (vmax + vmin)) ** 2
    R_analytic = float(((1.0 - n2) / (1.0 + n2)) ** 2)
    return R, R_analytic, vmax, vmin
