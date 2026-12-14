"""对自检工具的单元测试：用已知谱的合成信号钉死 FFT 记账。

这些函数如果算错了，selfcheck 会给出一个"看起来合理"的假数，
比直接报错危险得多。
"""
import numpy as np

from checks.lib.meep_checks import spectrum_y, amp_at


def test_spectrum_recovers_known_ky():
    n, ny = 4, 128
    sy = 1.2
    dy = sy / ny
    y = np.arange(ny) * dy
    m = 3                      # 已知 y 方向级次
    A = 2.5
    row = A * np.cos(2 * np.pi * m * y / sy) + 7.0
    profiles = np.tile(row, (n, 1))

    ky, amp = spectrum_y(profiles, dy)

    k_expected = 2 * np.pi * m / sy
    a = amp_at(ky, amp[0], k_expected, tol=0.1)
    assert np.isclose(a, A * ny / 2, rtol=0.02), (a, A * ny / 2)

    a_wrong = amp_at(ky, amp[0], 2 * np.pi * (m + 1) / sy, tol=0.1)
    assert a_wrong < a * 1e-6


def test_dc_preserved_as_reference():
    """m=0 必须保留：它是"相对 m=1"的参考项，去掉就全错。"""
    n, ny = 3, 64
    dy = 1.0 / ny
    profiles = np.full((n, ny), 5.0)
    ky, amp = spectrum_y(profiles, dy)
    assert np.isclose(amp_at(ky, amp[0], 0.0, tol=1.0), 5.0 * ny, rtol=1e-6)
    # 其余频点应为 0
    nonzero = amp[0].copy()
    nonzero[np.abs(ky) <= 1.0] = 0.0
    assert nonzero.max() < 1e-9


def test_exponential_decay_fit():
    alpha = 4.19
    xs = np.arange(0.20, 0.70, 0.02)
    amps = 3.0 * np.exp(-alpha * xs)
    slope, _ = np.polyfit(xs, np.log(amps), 1)
    assert np.isclose(-slope, alpha, rtol=1e-9)


if __name__ == "__main__":
    test_spectrum_recovers_known_ky()
    test_dc_preserved_as_reference()
    test_exponential_decay_fit()
    print("unit tests OK")
