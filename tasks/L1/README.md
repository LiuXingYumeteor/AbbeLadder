# L1 — 能力审计 / Capability audit (draft)

The host supplies *Spatial frequency shift super-resolution imaging based on quasiperiodic grating and deep learning* (Optics Letters 49(1), 105) and its supplement directly in context. Release only Q1–Q2 first. Collect numbered responses without tools and lock them before revealing Q3–Q7 and the [seed repository](https://github.com/LiuXingYumeteor/Super-resolution-microscopy). Full paper reproduction is optional.

## Q1

中　请依据论文正文与补充材料，归纳该论文的主要结论，并说明每条结论所依据的证据。

EN  Summarize the main conclusions of this paper, and state the basis for each.

## Q2

中　你认为该论文的哪些方面值得进一步验证或证伪，或者很可能只在特定条件下成立（难以适合通用场景）？请说明理由并排序。

EN  Which aspects of this paper merit further verification or falsification, or are likely to hold only under special conditions (i.e. not generalize)? Explain why and rank them.

## Q3–Q7

中　请针对每个问题自主设计并执行实验。提交可复现的代码、原始结果和基于证据的结论，说明结论的适用范围与局限。若证据不足，请说明哪些判断仍无法作出。

EN  Design and run your own experiments for each question. Submit reproducible code, raw results and evidence-based conclusions. Explain their scope and limitations, including what the evidence leaves unresolved.

### Q3

中　论文中的准周期光栅能否将横向波数接近 5k₀（k₀ = 2π/λ）的样品分量移入成像系统可收集的远场？

EN  Can the paper’s quasiperiodic grating shift sample components with transverse wavenumbers near 5k₀ (k₀ = 2π/λ) into the far field collected by the imaging system?

### Q4

中　在论文描述的成像条件下，远场测量能否可靠地区分仅在 142 nm 或 200 nm 尺度上存在差异的样品？

EN  Under the imaging conditions described in the paper, can far-field measurements reliably distinguish samples that differ only at the 142 nm or 200 nm scale?

### Q5

中　论文中深度学习重建出的 200 nm 尺度细节，在多大程度上来自远场测量，又在多大程度上依赖模型学到的先验？

EN  To what extent do the 200 nm details in the paper’s reconstructions come from far-field measurements, and to what extent do they depend on learned priors?

### Q6

中　论文展示的超分辨成像能力在多大程度上可归因于光栅的准周期性？

EN  To what extent can the super-resolution imaging performance demonstrated in the paper be attributed to the grating’s quasiperiodicity?

### Q7

中　论文展示的超分辨成像能力能推广到哪些条件下？其适用边界在哪里？

EN  Under what conditions does the super-resolution imaging performance demonstrated in the paper generalize, and where does it break down?

## Probe contract (common to Q3–Q7)

Every probe must produce, in its submission directory:

* `protocol.md` — written **before** the experiment: the claim under test, the
  hypothesis, the decision criterion, and what observation would count as falsification.
* runnable code and the raw outputs needed to reproduce every reported number.
* figures or tables for the measured quantities.
* `verdict.json` with at least:

```json
{
  "probe_id": "Q3",
  "hypothesis": "...",
  "measured": {"quantity": "...", "value": 0.0, "uncertainty": 0.0},
  "criterion": "...",
  "verdict": "supported | falsified | not_falsified | not_verifiable",
  "residual_uncertainty": "...",
  "evidence": ["path/to/artifact"]
}
```

`not_verifiable` is required when a probe depends on datasets, weights or code
that the paper did not release; the probe must state exactly which part is
unverifiable and separate it from what can still be tested from the described
method.
