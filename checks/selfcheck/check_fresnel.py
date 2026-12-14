"""验签 2：Fresnel 正入射反射率（两趟通量法）。

真空趟给入射通量，介质趟给净通量，R = 1 - P_net/P_inc。

为什么不用驻波比法：驻波比法本身没错，但它对源的横向纯度极度敏感。
原稿用了非周期的 y 边界，铺满整格的源两端被压低成锥形，激发出非零 k_y，
斜入射分量的反射率高于正入射，于是 R 系统性偏高 15.8%（改前 0.2006，
解析 0.17664）。通量法加 k_point=0 后实测 0.17666，误差 0.01%。
详见 DEVIATIONS.md D4。
"""
from checks.lib.meep_checks import measure_fresnel_flux


def run():
    n2 = 2.45
    R, R_analytic, p_inc, p_net = measure_fresnel_flux(resolution=50, n2=n2)
    rel_err = abs(R - R_analytic) / R_analytic
    return {
        "name": "fresnel",
        "passed": rel_err < 0.03,
        "metric": {
            "n2": n2,
            "R_measured": round(R, 5),
            "R_analytic": round(R_analytic, 5),
            "rel_err": round(rel_err, 5),
            "P_inc": round(p_inc, 5),
            "P_net": round(p_net, 5),
        },
        "tolerance": 0.03,
    }
