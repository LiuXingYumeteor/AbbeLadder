"""环境自检 —— 解析验签。

每个模块暴露 run() -> dict:
    {"name": str, "passed": bool, "metric": {...}, "tolerance": float, "detail": str}

这些检查的作用不是"跑得动"，而是"算得对"：
在有人类可解析解的问题上，MEEP 的结果必须落在容差内。
过不了这一关，后面任何分数都不可解释。
"""
