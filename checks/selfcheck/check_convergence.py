"""验签 5：网格收敛。

同一物理量在两种分辨率下必须一致（<2%），且都贴近解析解。
不一致说明测到的是阶梯近似误差，不是物理。
"""
from checks.lib.meep_checks import measure_fresnel_vswr


def run():
    n2 = 2.45
    R50, R_analytic, _, _ = measure_fresnel_vswr(resolution=50, n2=n2)
    R100, _, _, _ = measure_fresnel_vswr(resolution=100, n2=n2)

    diff = abs(R50 - R100)
    rel_err = abs(R100 - R_analytic) / R_analytic

    return {
        "name": "convergence",
        "passed": bool(diff < 0.02 and rel_err < 0.03),
        "metric": {
            "R_res50": round(R50, 5),
            "R_res100": round(R100, 5),
            "abs_diff": round(diff, 5),
            "R_analytic": round(R_analytic, 5),
            "rel_err_vs_analytic": round(rel_err, 5),
        },
        "tolerance": 0.02,
    }
