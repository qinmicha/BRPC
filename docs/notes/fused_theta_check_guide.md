# Fused θ recall 实验检查指南

写给 Astra。目的是让你能独立检查 fused θ recall 的实验设计、代码和结果。所有内容在本地 branch `recall-experiments` 上，最新 commit 是 `402d832`（之后只加了这份文档）。论文的 Experiments section 在 `docs/paper/soft_recall_brpc.tex`，由另一条工作线在写。

> **2026-12-10 更新：正式结果以第 11 节为准。** 第 1 节到第 9 节描述的是最初的 30 seeds 运行（修正前的 filter、用 q_t 预测、forecast 时刻的 θ error）。正式规则（用 q_{t+1|t} 预测、从 filtered posterior 汇报 θ error）下的 30 seeds 结果、新的检查工具和更正都在第 11 节。

## 1. 一句话结论和它依赖什么

在五个 cell 的 30 个 test seeds 上，fused θ recall（M1 版本）的 θ error 都显著低于 restart baseline，paired 95% t-CI 都不含 0。history 的 θ 的净贡献（fused − flat control）在 batch 小或者 mixed coverage 加 gate 时最大，在全区间 bs 20 和 mixed 不加 gate 时很小。

| cell | baseline | fused θ (M1) | fused − baseline | fused − flat control |
|---|---|---|---|---|
| 全区间 bs 6 | 0.171 | 0.103 | −0.068 [−0.075, −0.060] | −0.025 [−0.028, −0.022] |
| 全区间 bs 10 | 0.081 | 0.057 | −0.024 [−0.030, −0.018] | −0.011 [−0.014, −0.009] |
| 全区间 bs 20 | 0.051 | 0.040 | −0.011 [−0.016, −0.006] | −0.004 [−0.005, −0.002] |
| mixed 不加 gate | 0.209 | 0.167 | −0.042 [−0.047, −0.037] | −0.004 [−0.005, −0.003] |
| mixed + gate | 0.114 | 0.074 | −0.040 [−0.046, −0.033] | −0.032 [−0.036, −0.028] |

完整表格在 `figs/recall/s02/tf_summary/tf_cells.md`（五个 cell 并排）和 `tf_tables.md`（含 cyclic sudden）。

## 2. Setup

**环境（MultiRegime，`calib/recall/multiregime.py`）。** K = 10 个 regime，80 个 segment，每段 8 到 20 个 batch，ρ_s = 0.25。simulator 是 y_sim = sin(5θx) + 5x，真实系统 η = a1·x·cos(a2·x) + a3·x，noise sd 0.2。θ* 是 [0,1] 上的 L2 projection。regime 在 segment 内随 phase 漂移。每个 seed 有 6 条 stream：phase 模式（reset、random）× τ source（oracle、wCUSUM、BOCPD）。

**五个 cell。**

| cell | design | batch | local learner | 结果目录 | profile |
|---|---|---|---|---|---|
| 全区间 bs 6 | S：每个 batch 在 [0,1] 上 stratified | 6 | PS-BRPC-F | `tf_S6` | `p2tfS6` |
| 全区间 bs 10 | S | 10 | PS-BRPC-F | `tf_S10` | `p2tfS10` |
| 全区间 bs 20 | S | 20 | PS-BRPC-F | `tf_S` | `p2tfS` |
| mixed 不加 gate | H：batch size 取自 {6,10,20,40}，一半 batch 只落在 [c, c+0.5] | 混合 | PS-BRPC-F | `tf_Hn` | `p2tfHn` |
| mixed + gate | H | 混合 | PS-BRPC-F-Gate | `tf_H` | `p2tfH` |

结果目录都在 `figs/recall/s02/` 下。

**Cyclic sudden（`calib/recall/yx_streams.py`，env `sudden_cyc`，profile `yxc`，目录 `yxc`）。** 用 Yang Xu 原来的 `SuddenChangeDataStream`，只改一处：原版 4 个 a2 值单调递增不重复，这里让它们按 1、2、3、4 的顺序循环 5 轮，共 20 段。batch size 20，覆盖 [0,1]。段长 L ∈ {120, 200} 个观测，a2 jump ∈ {1, 2, 3}，5 个 seed，3 种 τ source，共 90 条 stream。

**Gate（`PFConfig.theta_gate_x`，local 后缀 `-Gate`）。** 一个 batch 的 x 没有落到 [0,1] 的全部四个四分之一区间时，particle filter 跳过 θ 的更新，δ 照常更新。在 design H 里恰好是那一半半区间 batch；全区间下 gate 从不触发。

## 3. 比较的方法（head 名字是代码和 raw 文件里用的）

| 文档里的叫法 | head 后缀 | 含义 |
|---|---|---|
| baseline (PS) | 以 `PS-` 开头的 method | restart baseline，每个 detected change 之后从头学 |
| 之前的方法 (both) | `:e0.45` | 历史 checkpoint 的 θ 和 δ 一起 pool，然后正常做 particle filter |
| flat control (tfflat) | `:e0.45:tfflat` | 和 fused θ 完全相同，只是 θ 的 prior 换成 flat。δ 照常 recall |
| fused θ (tf) | `:e0.45:tf` | 本方法：θ 的 prior 是历史 segment 的 hindsight posterior 的加权混合 |
| M1 版本 | 再加 `:M1` | 上面任一 recall learner 和 local learner 的 mixture（α = 0.2） |

不带 `:M1` 的是 hard decision：只要找到匹配就完全用 recalled learner。主表用 M1。

retrieval 都用同一个 strict head：mean curve 距离 threshold ε = 0.45，β = 1，m = 6（一段开头 6 个 batch 内搜索），最多 32 个 entrance，权重下限 1e-4。m 和 β 没有调过。

**Fused θ 的公式（`calib/recall/theta_fuse.py`，class `ThetaFuser`）。** θ 在 [0,3] 的 1201 点 grid 上。
- batch likelihood：l_t(θ) = exp(−SSE_t(θ) / (2 s_t²))，SSE 是 y 和 simulator 的残差平方和，s_t² = max(σ_ε², min_θ SSE_t / N_t)。它不经过 δ。
- transition：(1 − h)·N(θ, q²) + h·flat。
- 每个 segment 结束时做 forward filter 加 backward pass，得到该段每个 batch 的 hindsight posterior s_b。
- 搜索步的 prior：(1 − w_flat)·Σ_a q_a·s_a + w_flat·flat，其中 a 是匹配到的 entrance，q_a 是 retrieval 权重。然后在当前段的 batch τ..t 上 filter。
- 搜索阶段结束后每个 batch 推进一步。
- gate 打开时，半区间 batch 的 l_t = 1。
- recalled learner 的 θ particles 从 p_t 抽样（`RecalledLearner.from_fused`），δ 从历史借。搜索结束后每个 batch 把 θ particles 按 rank 换成 p_t 的新样本（`RecalledLearner.fuse_move`），每个 particle 保留自己的 δ。

## 4. Metrics 和统计

- `theta_err` = |posterior mean θ − θ*|，主指标。`rmse_f`、`ls_joint`（joint log score）、`cov90`（90% interval 的 coverage）是次要指标。
- 都是 forecast 指标：对 batch t 的预测用的是 t − 1 之后的状态。
- 子集：`all` 全部 forecast；`rev` 真实 revisit 的 segment；`rev3` revisit 段里第 2 到 4 个 batch（n_true ∈ [2,4]）；`revdet3` 同样但按 detected restart 计数。
- 统计：每个 seed 先对它的 6 条 stream 取平均，再对 seed 做 paired difference，95% t-CI（30 seeds 时自由度 29）。脚本是 `calib/recall/summarize_tf.py` 里的 `ci` 和 `ser`。

## 5. Seeds 和调参

- validation seeds 1000 到 1009，test seeds 0 到 29，定义在 `calib/run_recall_multiregime.py`（`VAL_SEEDS`、`TEST_SEEDS`）。
- 调的三个超参：random walk sd q、reset hazard h、flat 权重 w_flat。只用 validation seeds，cell 是全区间 bs 20 和 mixed + gate 合并，criterion 是 hard decision fused head 在全部 forecast 上的平均 θ error。
- 调参脚本 `calib/recall/tune_theta_fuse.py` 不重跑 learner：它重新生成 stream，用 baseline 存下的 restart 时间重复 strict head 的搜索，再对每组 (q, h, w_flat) 跑 grid filter。和真实 head 在一条 pilot stream 上对过，全区间下 θ 的平均差 1e-4。
- 结果在 `figs/recall/s02/tuned_tf.json` 和 `tuned_tf.grid.csv`：q = 0.05，h = 0.02，w_flat = 0.02，validation θ error 0.0531（baseline 0.0854）。

## 6. 我自己做的判断（请重点看）

1. **h 和 w_flat 没取 grid 最优。** grid 最优在 h = 0.002、w_flat = 0.002（0.0513），和 0.02 的差别在一个 standard error（0.003）之内。h = 0.02 是这个范围内最大的 hazard，w_flat 取了同样的 0.02，保留对错误 recall 的保护；更正：w_flat = 0.1（在 h = 0.02 下）当时也在一个 standard error 之内（0.0541 对 threshold 0.0545），所以 w_flat 不是“范围内最大的值”，而是我定的。q 取 grid 最优 0.05。
2. **particle 按 rank 跟随。** 5 seed pilot 里搜索结束后是用 log p_t − log p_{t−1} 给 particles reweight，posterior 移出 particle 范围时会丢失。正式实验改成按 rank 替换。所以正式结果和 pilot 的实现不同。
3. **Cyclic sudden 的设置**（5 轮、L、jump 的取值）是我定的，不是 Yang Xu 原文里的。
4. **gate 的判据**（四个四分之一区间都要有点）是固定的，没有调。

## 7. 怎么复现

环境：repo 根目录，`conda run -n BRPC python ...`（或本机的 `.venv/Scripts/python`）。8 个 worker 时每个 30 seed 的 cell 大约 48 分钟。run 可以断点续跑，已完成的 job 会跳过。

```
# 调参（约 5 分钟加 20 分钟）
python -m calib.run_recall_multiregime --profile p2tv --workers 8 --tuned figs/recall/s02/tuned.json --out_dir figs/recall/s02/theta_val
python -m calib.recall.tune_theta_fuse --dir figs/recall/s02/theta_val --tuned figs/recall/s02/tuned.json --out figs/recall/s02/tuned_tf.json
python -m calib.recall.tune_theta_fuse --dir figs/recall/s02/theta_val --tuned figs/recall/s02/tuned.json --out figs/recall/s02/tuned_tf.json --q 0.05 0.1 --h 0.002 0.005 0.02 --w 0.002 0.005 0.02

# 五个 cell 和 cyclic sudden
python -m calib.run_recall_multiregime --profile p2tfS   --workers 8 --tuned figs/recall/s02/tuned_tf.json --out_dir figs/recall/s02/tf_S
python -m calib.run_recall_multiregime --profile p2tfH   --workers 8 --tuned figs/recall/s02/tuned_tf.json --out_dir figs/recall/s02/tf_H
python -m calib.run_recall_multiregime --profile p2tfS6  --workers 8 --tuned figs/recall/s02/tuned_tf.json --out_dir figs/recall/s02/tf_S6
python -m calib.run_recall_multiregime --profile p2tfS10 --workers 8 --tuned figs/recall/s02/tuned_tf.json --out_dir figs/recall/s02/tf_S10
python -m calib.run_recall_multiregime --profile p2tfHn  --workers 8 --tuned figs/recall/s02/tuned_tf.json --out_dir figs/recall/s02/tf_Hn
python -m calib.run_recall_multiregime --profile yxc     --workers 8 --tuned figs/recall/s02/tuned_tf.json --out_dir figs/recall/s02/yxc

# 表格
python -m calib.recall.summarize_tf --S figs/recall/s02/tf_S --H figs/recall/s02/tf_H --Hplain figs/recall/s02/step2b --yxc figs/recall/s02/yxc --out figs/recall/s02/tf_summary
python -m calib.recall.summarize_tf_cells --root figs/recall/s02 --out figs/recall/s02/tf_summary
```

注意：第二条 tune 命令会用更细的 grid 覆盖 `tuned_tf.json`，最终文件里的取值是按第 6 节第 1 点手工定的，文件里的 `rule` 和 `best_on_grid` 字段记了这一点。`figs/` 在 `.gitignore` 里，repo 里只 force-add 了 summary 表格和 tuned json；每条 stream 的 raw 文件（`raw/*.csv.gz`、`meta/*.json`）只在 Michael 的机器上。

快速检查单条 stream 可以加 `--seeds 0 --limit 1`，约 2 分钟。

## 8. 建议的检查

1. **没有用 test seeds 调参。** 看 `tune_theta_fuse.py`：输入只有 `theta_val`（profile `p2tv` 只跑 `VAL_SEEDS`），θ* 只进 criterion。
2. **在线性。** `ThetaFuser.posterior` 在时间 t 只用到已完成 segment 的 smoothed posterior 和当前段 τ..t 的 batch；entrance 规则是 a ≤ min(e − m + 1, τ − max(m, n))，在 `calib/recall/driver.py` 的 `Tracker.entrances`。检查没有用到未来 batch 或真实的 regime label。wCUSUM 和 BOCPD 两种 τ source 完全不用 oracle 信息。
3. **fused − flat control 隔离的是 history 的 θ。** 两个 head 的 `HeadSpec` 只差 `th_fuse`（"hist" 对 "flat"），q、h、δ 的 recall、retrieval 都相同。看 runner 里 `p2tfS` 的 head 定义。
4. **gate 在全区间下是 no-op。** `figs/recall/s02/covgate/summary` 里全区间加 gate 和不加 gate 的数字完全相同（5 seeds）。
5. **旧 profile 没被改动。** 新行为都是 opt-in（`HeadSpec.th_fuse` 默认 "none"，`tf_h` 默认 0.1 且不进旧的 retrieval key）。我在每次改代码后重跑 `--profile p2gb --limit 1`，和存下的 raw 文件最大差 0。
6. **baseline 一致。** mixed 不加 gate 的 baseline 在 `tf_Hn` 和更早的 `step2b` 里是同样的 stream，θ error 都是 0.209。
7. **重新生成表格。** 跑第 7 节最后两条命令，和 repo 里的 `tf_cells.md`、`tf_tables.md` 应该逐字相同。
8. **随机抽一条 stream 重跑**，和 raw 文件比较（同一 seed 下结果是确定的）。

## 9. 已知的 caveats

1. **flat control 也借 δ。** 所以 flat control − baseline 在 rmse_f、ls_joint、cov90 上的改善主要是 δ recall，不是 estimator。estimator 本身（flat control 相对之前的方法）在 rmse_f 上只有 −0.002 到 −0.004，实质贡献只在 θ error。
2. **M1 版本相对之前的方法**，在全区间下 ls_joint 略差（−0.009 到 −0.019），cov90 略差（−0.008 到 −0.018）；θ error 和 rmse_f 更好。
3. **hard decision 版本**的 θ error 更低，但全区间 bs 20 下 ls_joint 和 baseline 持平，cov90 低 0.013。
4. **mixed + gate 下 flat control 不如之前的方法**（θ error 高 0.020）。gate 丢掉一半 batch 的 θ 信息后，flat prior 不够用。
5. **方法开发时看过 test seeds 0 到 4。** fused θ 的 5 seed pilot（`figs/recall/s02/theta`）用的是 test seeds 0 到 4，hazard 这一项就是看了 seed 0 之后加的。超参是之后在 validation seeds 上调的。只用没碰过的 seeds 5 到 29（25 个）时，M1 的 θ error 差异是：fused − baseline −0.067、−0.025、−0.012、−0.043、−0.039，fused − flat control −0.024、−0.011、−0.003、−0.004、−0.031（按第 1 节的 cell 顺序），CI 都不含 0，结论不变。
6. **超参只调了一轮**，grid 是 4 × 5 × 5 的子集（见 `tuned_tf.grid.csv`），m、β、ε 沿用之前的值。
7. **Cyclic sudden 只有 5 个 seed**，history 的净贡献只有 −0.002；改善集中在 wCUSUM，BOCPD 下约为 0。这个环境下 baseline 已经能很快学准 θ。
8. **环境是我们自己设计的 MultiRegime**，recurring regime 是它的前提。Yang Xu 原来的 sudden 和 mixed 环境没有 recurring regime，recall 在那里基本等于 baseline（`figs/recall/s02/yx/summary`）。
9. **这些 commit 只在本地**，没有 push。

## 10. Review 之后的修正（2026-12-09）

外部 review 在 commit `d26b39d` 上发现三点，已在 `1587c54` 和之后一个 commit 里处理：

1. **转移矩阵方向写反。** K 是行归一化的，forward 应该用 Kᵀ p，backward 用 K(l·b)。已改正，并加了测试 `python -m calib.recall.test_theta_fuse`（grid 两端质量守恒；7 个格点、3 个 batch 穷举全部路径，误差 3e-16）。第 1 节的表和 `figs/recall/s02/tf_*` 都是修正前算的。
2. **预测用的 θ。** 新增选项 `HeadSpec.tf_fc`："post"（默认，沿用更新后的 q_t）和 "pred"（用 q_{t+1|t} = (1−h)Kᵀq_t + hU 的样本，按 rank 替换，每个 particle 保留自己的 δ；posterior 只在下一批到来时推进一次）。
3. **没有 discrepancy 的来源**在 predictive 里不再被丢掉。

修正后的检查运行在 `figs/recall/s02/v2/`：validation 上 θ error 仍是 0.053；五个 cell 在 seeds 5 到 9 上重跑，修正前后所有指标在三位小数上相同（`v2/summary/tf_old_new.md`）。原因是 kernel 对称，K 和 Kᵀ 只在 grid 两端不同。"pred" 相对 "post"（M1）：θ error +0.000 到 +0.002，ls_joint +0.05 到 +0.11，cov90 +0.006 到 +0.012。正式方法用哪种预测由 Michael 决定。

这些修改经过 Codex（只读）和两轮独立检查，没有发现正确性问题。注意：runner 的跳过规则不识别代码改动，修正后的运行必须写到新目录。

## 11. 正式规则和 30 seeds 正式结果（2026-12-10）

**规则（Michael 决定）。** fused head 预测 batch t+1 时用 q_{t+1|t} = (1−h)Kᵀq_t + hU 的样本（`HeadSpec.tf_fc = "pred"`，flat control 相同）。所有方法的 θ error 都从 filtered posterior 汇报：`theta_err` = |E[θ | batches ≤ s] − θ*_s|。旧的 forecast 时刻定义保留为 `theta_err_fc`。超参不变（q 0.05，h 0.02，w_flat 0.02）；在新 criterion 下重新核对过 validation（0.0301，grid 最优 0.0280，standard error 0.0023，baseline 0.0636）。

**实现。** raw 文件新增两列。`theta_filt`：做出这一行预测的那个状态的 posterior mean，在任何 θ transition 之前；batch t+1 的行里放的是 E[θ | ≤ t]。它和 `theta_hat` 只在两类行不同：pred head（`theta_hat` 是 q_{t+1|t} 样本的均值），以及 `:M1` head（`theta_hat` 用预测权重 (1−α)p_t + α/2 混合，`theta_filt` 用 filtered 权重 p_t，记在 `pi_rec_filt`）。`summarize_tf` 里一行的 `theta_err` = |这一行的 theta_filt − 上一行的 theta_star|，子集标记用这一行自己的，所以同一个子集里所有指标说的是同一批状态；`rev3` = 真实 revisit 段里看过 1 到 3 个 batch 之后的状态。

**这条规则对各方法意味着什么（独立检查读了代码并从 raw 文件重放过）。**
- particle filter 类（oracle 和 wCUSUM 下的 baseline、`:off`、`:e0.45`）：更新 batch t 时 reweight，effective sample size 低于 N/2 时 resample 并加 N(0, 0.1²) 的噪声；更新和下一次预测之间没有别的步骤，同一组 particles 既是估计也是预测，规则对它们是 no-op。
- BOCPD baseline：预测是最多 5 个 expert 按 batch t 之后的 run-length posterior 加权的 mixture，hazard 只在更新里进入一次，所以 `theta_hat` 就是 filtered mean。BOCPD stream 上的 recall head 只替换 anchor expert（质量平均 0.94），它的估计包含其他 expert。
- 带 gate 的 learner：没通过 gate 的 batch 不改变 particle filter；fused filter 把它当作缺失观测，只做 transition。

**结果目录。** `figs/recall/s02/v3/`：`tuned_tf.json`、`tf_{S6,S10,S,Hn,H}`（各 30 seeds，全部来自 commit `d3d7253`，表头里有每个 cell 的代码版本）、`summary/tf_cells.md`（30 seeds）、`summary_seeds5-29/tf_cells.md`、`summary_seeds5-9/tf_cells.md`、`summary/tf_gate_prior.md`。

θ error（全部 batch，M1，30 seeds，paired 95% t-CI）：

| cell | baseline | 之前的方法 | flat control | fused θ | fused − baseline | fused − flat control |
|---|---|---|---|---|---|---|
| 全区间 bs 6 | 0.154 | 0.124 | 0.109 | 0.082 | −0.072 [−0.079, −0.064] | −0.027 [−0.030, −0.024] |
| 全区间 bs 10 | 0.062 | 0.053 | 0.048 | 0.036 | −0.026 [−0.032, −0.019] | −0.012 [−0.014, −0.009] |
| 全区间 bs 20 | 0.031 | 0.027 | 0.023 | 0.019 | −0.012 [−0.017, −0.007] | −0.004 [−0.006, −0.002] |
| mixed 不加 gate | 0.193 | 0.195 | 0.155 | 0.151 | −0.042 [−0.047, −0.037] | −0.004 [−0.005, −0.003] |
| mixed + gate | 0.095 | 0.066 | 0.087 | 0.053 | −0.042 [−0.049, −0.035] | −0.034 [−0.038, −0.029] |

只用 seeds 5 到 29：fused − baseline 是 −0.071、−0.026、−0.013、−0.043、−0.042。相对之前的方法，fused M1 的 ls_joint 在五个 cell 都更高（+0.07 到 +0.11），第 9 节 caveat 2 里“全区间下 ls_joint 略差”在正式规则下不再成立；cov90 在全区间 bs 10 和 bs 20 下仍略低 0.004 到 0.006。

**复现和检查。**

```
for p in S6 S10 S Hn H: python -m calib.run_recall_multiregime --profile p2tf$p --workers 8 --tuned figs/recall/s02/v3/tuned_tf.json --out_dir figs/recall/s02/v3/tf_$p
python -m calib.recall.summarize_tf_cells --root figs/recall/s02/v3 --out figs/recall/s02/v3/summary
python -m calib.recall.check_tf_raw --dir figs/recall/s02/v3/tf_S6      # 每个 cell 都应是 ALL CHECKS PASS
python -m calib.recall.diag_tf_gate --dir figs/recall/s02/v3/tf_H --out figs/recall/s02/v3/summary
python -m calib.recall.test_theta_fuse ; python -m calib.recall.test_tf_report
```

汇总脚本现在遇到不完整的 cell 会停下（`--allow_incomplete` 才继续，并把警告写进表里）。runner 的跳过规则不识别代码改动：改了 run-time 代码必须写到新目录，续跑时版本不同会打印 WARNING。

**新增的 caveats。**
1. **mixed + gate 里的 prior-only 状态。** restart 落在没通过 gate 的 batch 上时，带 gate 的 baseline 在下一个通过 gate 的 batch 之前一直停在 prior 样本（均值 1.5）。这些状态占的比例不大，但占了 baseline θ error 的很大一部分，fused head 在这些状态用的是 history 的 prior（flat control 也是 1.5）。这是 recall 的正当收益，但读这一格时要知道；拆分见 `tf_gate_prior.md`。
2. **rev3 的含义变了。** 现在是看过 1 到 3 个 batch 之后的状态；旧表（第 1 节）是对第 2 到 4 个 batch 的预测，两者说的是同一批状态，但 θ error 的对照真值不同（同一 batch 对下一 batch）。
3. **旧目录**（`tf_*`、`v2/tf_*`）用新的汇总脚本重新生成时数字会和 repo 里当时提交的表不同，因为 θ error 的定义变了；第 8 节第 7 点只对 `v3` 成立。
4. **这一轮代码经过的检查。** Michael 自己的 review、Codex（只读）、四轮独立检查（其中一轮从 raw 文件独立重算了表里全部数字，一轮逐列比对了修正前后的 raw 文件）。检查发现并已修正的问题：transition 矩阵方向、M1 汇报 θ 时用了预测权重、汇总脚本接受不完整的 cell。
