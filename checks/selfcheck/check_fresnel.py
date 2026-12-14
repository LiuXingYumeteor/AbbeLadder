"""验签 2：Fresnel 正入射反射率（驻波比法）。

源与介质界面之间同时存在入射波与反射波，形成驻波。
R = ((|Ez|max - |Ez|min) / (|Ez|max + |Ez|min))^2

这个方法不需要参考仿真、不依赖能流符号约定，是光学里最皮实的测法。
"""
from checks.lib.meep_checks import measure_fresnel_vswr


def run():
    n2 = 2.45
    R, R_analytic, vmax, vmin = measure_fresnel_vswr(resolution=50, n2=n2)
    rel_err = abs(R - R_analytic) / R_analytic
    return {
        "name": "fresnel",
        "passed": rel_err < 0.03,
        "metric": {
            "n2": n2,
            "R_measured": round(R, 5),
            "R_analytic": round(R_analytic, 5),
            "rel_err": round(rel_err, 5),
            "Vmax": round(vmax, 4),
            "Vmin": round(vmin, 4),
        },
        "tolerance": 0.03,
    }
