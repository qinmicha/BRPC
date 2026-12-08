# Soft Historical Recall 实验结果汇总（供外部审阅）

日期：2026-12-08。本文自成一体：读者没有我们的代码和数据，所以 setup、方法定义、对照、指标都写全了。除非特别说明，表格里的每个数是 30 个 test seed 上 within-seed paired difference 的均值和 95% t-interval；第 8 节的 pilot 只有 5 个 test seed。两种 phase mode 从不合并。文字里的范围指 6 个 cell（3 种 τ source × 2 种 phase mode）上的最小到最大值。

---

## 0. 一页结论

1. **Recall 相对 restart baseline 有稳定收益**（σ_eps = 0.2，30 seeds）：next-batch joint log score +0.18 到 +0.69 nats/point，revisit 后前三次预测的 RMSE 降 0.032 到 0.073。
2. **log score 的收益不需要“借对历史”**：random-history control（借同样多、同样权重、但随机挑的历史）拿到几乎全部 log score gain（method − control 为 −0.020 到 +0.016）；equal-weight pool（不做任何 matching）同样如此。
3. **RMSE 的收益需要 matching**：revisit 后前三次预测，method 比 random control 的 RMSE 低 0.010 到 0.052（ε = 1.5）和 0.023 到 0.053（ε = 0.45），所有 CI 不含 0；只看 restart 之后的预测是 0.031 到 0.064 和 0.035 到 0.068。
4. **为什么借什么历史都能涨 log score**：baseline 的 predictive 太窄（90% interval 的 coverage 只有 0.78 到 0.83），log score 对此很敏感；任何第二个 component 都把 predictive 拉宽。另外检测延迟期（regime 已变、learner 还没 restart）只需要 hedge。
5. **Pilot（5 seeds）证实了第 4 点**：不用任何历史、只把 baseline 的 covariance 乘 1.5²，就拿到 M1 log score gain 的 52% 到 65%；自适应的 local + wide 两 component mixture（同样不用历史）在 oracle τ 和 BOCPD τ 下与 ε = 1.5 的 recall mixture 相差不到 0.04，与 equal-weight pool 的差的 CI 含 0；wCUSUM τ 下仍低 0.06 到 0.11。
6. **扣掉 width 之后 matched history 仍有净贡献**：local + strict recall（ε = 0.45）+ wide 三 component mixture 在所有 cell 都最好，比 local + wide 再高 +0.08 到 +0.18（6 个 cell 的 CI 都不含 0），并保留 RMSE gain，coverage 0.895 到 0.907。
7. **起作用的是 discrepancy δ，不是 θ particles**（pilot 的 2×2）：只借 δ ≈ 两个都借；只借 θ ≈ 什么都不借。没有任何一种借法改善 θ error。
8. 主要 caveat：pilot 只有 5 seeds；wide component 的系数 c 选在了 grid 上限；simulator 是 sin 曲线、真实系统与 simulator 差得远，θ 本身 weakly identified；“recall 传递的是 δ 修正后的 function 而非 θ” 在 digital twin / KOH 语境下有隐患（第 9 节）。

---

## 1. Setup

### 1.1 问题

Online Bayesian calibration（Kennedy–O'Hagan 形式）：y = y_s(x, θ) + δ(x) + ε。数据按 batch 流式到达，真实系统在若干 **regime** 之间切换，同一个 regime 会反复出现（revisit）。现有方法 BRPC 在检测到 changepoint 后从 prior **restart**，丢掉全部历史。Soft Historical Recall（下称 recall / SR）在 restart 之后从历史 checkpoint 里找“像当前 segment”的片段，把那时的 posterior 借回来。

### 1.2 Simulator 和真实系统

- Simulator：y_s(x, θ) = sin(5θx) + 5x，θ ∈ [0, 3]，prior 为 U[0, 3]。
- 真实系统（regime k，phase s）：ζ(x) = a1 · x · cos(a2 · x) + a3 · x，a3 = 5。所以真实的 discrepancy 是 a1 x cos(a2 x) − sin(5θx)，量级不小（a1 ∈ [1.5, 3]，而 simulator 的振荡项幅度是 1）。
- 观测：y = ζ(x) + N(0, 0.2²)，x ∈ [0, 1]。
- θ* 定义为 L2 projection：θ* = argmin_θ ∫₀¹ (y_s(x, θ) − ζ(x))² dx。θ error = |θ̂ − θ*|，θ̂ 是 forecast 的 posterior mean。

### 1.3 Regime、segment、batch（MultiRegime 环境，design H）

- K = 10 个 regime：8 个 base regime，a1 ~ U[1.5, 3]，b0 ~ U[5, 9.5]，b1 = b0 + U[−1, 1]，两两 mean curve 的 L2 距离 ≥ 0.25；另有 2 个 “confusable” regime，是某个 base regime 的 a2 平移 ±0.3，与它的 base regime 更近（例如 seed 0 里是 0.23）。不同 regime 的 mean curve 距离大多在 0.3 到 1.6 之间。
- regime 内部随 phase 缓慢变化：a2(s) = b0 + (b1 − b0) · s / 29，s 是 segment 内的 batch 序号加起始 phase。**phase mode = reset**：每次访问都从 s = 0 开始；**phase mode = random**：每次访问从随机的 s0 开始。
- 每条 stream 80 个 segment，segment 长度在 8 到 20 个 batch 之间均匀抽取，平均约 1120 个 batch、79 个真实 changepoint。
- 转移结构：ρ_s = 0.25，即 10 个 regime 里有 2 个是 “structured” 的（以 0.9 的概率转到固定的后继 regime），其余均匀转移。每个 regime 平均被访问 8 次。
- batch：大小从 {6, 10, 20, 40} 随机抽；x 以 0.5 的概率覆盖 [0, 1]，否则只覆盖半个区间 [c, c + 0.5]，c ∈ {0, 0.25, 0.5}。
- validation seeds 1000 到 1009 只用于调参；test seeds 0 到 29 用于报告。

### 1.4 Local learner（baseline，记作 PS）

合作者 repo 里的 particle-specific BRPC-F：

- θ：1024 个 particle 的 particle filter，random-walk move。PF 的 weight 更新用 **discrepancy-free likelihood**（只看 y 与 y_s(x, θ_i) 的残差，方差 σ_eps²）。
- δ：每个 particle 有自己的 GP discrepancy，建在 20 个 fixed support points 上，对残差 y − y_s(x, θ_i) 做 online Bayesian update；所有 particle 共享 covariance 和 kernel hyperparameters。
- 下一个 batch 的 predictive 是 particle 上的 Gaussian mixture：Σ_i w_i · N(y_s(X, θ_i) + δ_i(X), Σ_δ + σ_eps² I)，对整个 batch 是 joint 的。
- changepoint 时刻 τ 的三种来源：**oracle**（真实 changepoint）、**wCUSUM**、**BOCPD**（后两个是 repo 自带的 detector）。检测到之后 learner 从 prior restart（θ 回到 U[0, 3]，δ 清空）。detector 既有延迟也有 false alarm：每条 stream 平均 restart 157 次（wCUSUM）和 166 次（BOCPD），而真实 changepoint 是 79 个。
- **σ_eps**：repo 和 BRPC 论文默认 0.05，而数据噪声是 0.2。第一轮实验（P1）用 0.05；之后（P2，本文的主体）全部用 σ_eps = 0.2，与数据噪声一致。

### 1.5 Recall 方法

1. **Mean curve**：对每个 batch b 单独估一条 mean curve μ̂_b（50 个 grid point 上的 y_s + δ 的后验均值），用固定的设定（θ 的 uniform grid prior、tempered likelihood、固定 SE kernel），**不读任何 learner 的状态**，所以 recall 不会反过来影响后面的距离。
2. **Archive**：每个 batch 之后保存 local learner 的 checkpoint（θ particles、weights、每个 particle 的 δ mean、δ covariance、support 和 hyperparameters）。
3. **Search**（restart 后的前 m = 6 个 batch，n = 1, …, m）：历史上每个已结束 segment 里的每个位置 a 都是一个候选 “entrance”。距离 D²(a) = 当前 segment 前 n 个 batch 与历史上 a 开始的 n 个 batch 的 mean curve 的 L2² 距离的平均。候选集 Q = {a : D(a) ≤ ε}，权重 q_a ∝ exp(−β · n · D²(a))，最多保留权重最大的 32 个。
4. **Recalled learner**：把 Q 里每个 entrance 在 “历史上走了 n 步之后” 的 checkpoint 拿出来，particle 按 q_a · w_i 合并后重采样出 1024 个（每个 particle 带着它原来的 δ），再用当前 batch 更新一步。前 m 个 batch 每步都重建；n = m 之后它像普通 learner 一样继续更新。
5. **怎么用**：
   - **hard decision（M0）**：只要 Q 非空，就用 recalled learner 替换 local learner 做预测。
   - **M1 mixture**：p = π_loc · p_loc + π_rec · p_rec。π_rec 的初值是 clip(1 − D_min / ε, 0.05, 0.95)；每个 batch 之后 π ∝ π · p(Y_t | X_t)，再做 fixed share：π ← (1 − α) π + α / 2，α = 0.2。
6. 所有预测都在看到 Y_t 之前冻结（代码里有 audit 计数器确认）。

**两个 threshold**（m 和 α 固定不调）：

- **ε = 1.5, β = 0.3**：在 validation seeds 上按 log score 调出来的。几乎不筛选：first visit 时 99.7% 以上的 search step 都会借历史（平均 23 到 27 个 entrance）。
- **ε = 0.45, β = 1**：“strict matching”，不是 validation 选的，作为并列设定报告。first visit 时 43% 到 56% 的 search step 会借（5 到 8 个 entrance）。

### 1.6 对照

| 名称 | 定义 |
|---|---|
| PS（baseline） | 只有 local learner，restart 后从 prior 开始 |
| equal-weight pool（`nomatch`） | 不做 matching：所有可用 entrance 等权（ε = 10⁶，β = 0，不设上限），其余与方法相同 |
| random-history control（`rand`） | 在方法借 k 个 entrance、权重 q_1 ≥ … ≥ q_k 的每个 batch，control 也借 k 个、用同样的权重，但 entrance 是从当时所有可用 entrance 里均匀随机抽的；方法不借时 control 也不借。固定了 “何时借、借多少、权重多集中”，只改变 “借哪些” |
| two-learner control（只在 step 1） | local learner 与第二个独立的 restart learner 做 M1 mixture，没有任何历史 |
| widened baseline（`wide c`，pilot） | baseline 的 forecast，每个 particle 的 conditional covariance 乘 c²；mean 不变，所以 RMSE 与 baseline 完全相同 |
| local + wide（`LW c`，pilot） | local forecast 与它的 widened 版本做 M1 型 mixture（权重按 predictive likelihood 自适应），没有任何历史 |
| local + strict + wide（`M3w c`，pilot） | 三 component mixture：local、ε = 0.45 的 recalled learner（存在时）、widened local。权重在每次 restart 时重置；wide 以 0.5 的权重进入，recall 以距离规则的权重进入并把其余按比例缩小；更新规则同 M1 |
| local + strict + pool（`M3p`，pilot） | 同上，但 vague component 换成 equal-weight pool 的 recalled learner |

### 1.7 指标

- **ls_joint**：下一个 batch 的 exact joint mixture log density 除以 batch 大小（nats/point，越高越好）。
- **rmse_f**：forecast mean 对无噪声真实曲线 ζ(x) 的 RMSE（越低越好）。
- **两个事先固定的 primary metric**（在 random control 跑任何 test seed 之前定下）：
  1. Primary 1：全部预测上的 ls_joint；
  2. Primary 2：true revisit 的第 2 到第 4 个 batch 的 rmse_f（子集 `rev3`，即观察到 revisit 的第一个 batch 之后的前三次预测），不管是否检测到、是否借了历史。
- 常用子集：`rev3_after` / `rev3_before`（rev3 中 local learner 已经 / 尚未在这次 revisit 上 restart 的预测）；`det3`（local learner 每次 restart 后的前三次预测）。
- Coverage：对每个观测点，在 exact mixture 的 marginal CDF 上取值，落在 [0.05, 0.95] 记为被 90% interval 覆盖。

### 1.8 Baseline 的水平（30 seeds，全部预测）

@@LEVELS@@

---

## 2. P1（σ_eps = 0.05，论文默认设定）简述

- 调参结果 ε = 0.6，β = 3，m = 6。Recall（hard decision）相对 baseline 的 log score +2.5 到 +5.2，M1 mixture +4.9 到 +8.1；RMSE 只有 mixture 略好（0.007 到 0.023）；θ error 反而变差（+0.04 到 +0.13）。
- 但这个设定下所有 learner 都严重 overconfident（模型噪声 0.05、数据噪声 0.2）：baseline 的 log score 是 −11 到 −18 nats/point，5% 到 12% 的预测低于 −30。所以 P1 的 log score 数字主要反映 overconfidence，之后改用 σ_eps = 0.2。
- θ error 变差的原因是 mode flip：discrepancy-free 的 PF likelihood 在 θ ≈ 0 附近有第二个 mode，半区间的 batch 更偏向它；recall 的 pooled particles 经常带着这个 mode。

---

## 3. Step 1（σ_eps = 0.2，30 seeds）：recall 相对 baseline

所有 learner、checkpoint、检测时刻都在 σ_eps = 0.2 下重新计算。

- **M1（ε = 1.5）− baseline**：log score +0.51 到 +0.69（oracle、wCUSUM τ），+0.18 到 +0.20（BOCPD τ）；全部预测上的 RMSE 低 0.029 到 0.041（9% 到 12%），CRPS 低 0.015 到 0.026。所有 CI 不含 0。θ error 没有变好（差 0.01 到 0.05）。
- **hard decision 不安全**：log score +0.12 到 +0.52，RMSE 没有收益。
- **two-learner control**：两个 restart learner 的 mixture 只比 baseline 高 +0.007 到 +0.044，是 M1 gain 的 4% 到 8%。所以收益不是 “平均两个 learner” 带来的。
- **equal-weight pool 拿到了全部 log score gain**：+0.51 到 +0.72（oracle、wCUSUM），+0.22 到 +0.24（BOCPD），与 M1 持平或略高。但它拿不到点预测精度：RMSE gain 只有 M1 的四分之一到五分之二（BOCPD 下为 0），θ error 比 baseline 差 0.05 到 0.10。
- **检测延迟期的贡献很大**：regime 已变但尚未 restart 的预测上，每次预测的 gain 是 +1.3 到 +1.5（wCUSUM）和 +0.44 到 +0.46（BOCPD），占 M1 总 gain 的约 60% 和 40%。
- **false alarm 之后**的 gain 与真实 change 之后一样大（wCUSUM：+0.36 到 +0.39 对 +0.32 到 +0.38）。
- **n = m 之后继续 recall**（每个 batch 都继续搜索并添加新的 recalled expert）只多 +0.10（oracle）和 +0.03（detected τ），且几乎都在检测延迟期。

---

## 4. Step 2（σ_eps = 0.2，30 seeds）：random-history control 与主表

### 4.1 Primary 1：全部预测的 joint log score，各方法减 baseline

列名：`M1` = ε 1.5 的 M1 mixture；`e0.45:M1` = ε 0.45；`nomatch:M1` = equal-weight pool；`rand:M1`、`e0.45:rand:M1` = 两个 threshold 各自的 random-history control。

@@T|s2|### 3.1 Primary 1|0@@

方法之间的对比：

@@T|s2|### 3.1 Primary 1|1@@

读法：三种带历史的 head 和 random control 彼此相差不超过 0.04，都远高于 baseline。M1 − rand:M1 在 oracle τ 下是 +0.015 / +0.016，wCUSUM 下为 0，BOCPD 下是 −0.02（control 更好）。strict threshold 比 tuned threshold 的 log score 低 0.03 到 0.28。

### 4.2 Primary 2：revisit 后前三次预测的 RMSE，各方法减 baseline（负数更好）

@@T|s2|### 3.2 Primary 2|0@@

方法之间的对比：

@@T|s2|### 3.2 Primary 2|1@@

水平值：

@@T|s2|### 3.2 Primary 2|2@@

读法：两个 threshold 在每个 cell 都好于 baseline 和各自的 random control。equal-weight pool 和 random control 在 oracle τ 下比 baseline 差，在 detected τ 下比 baseline 好（原因见 4.3）。

### 4.3 按检测状态拆开 Primary 2

detected τ 下，rev3 的一部分预测是在 local learner 还没有在这次 revisit 上 restart 时做的（由上一个 segment 的 learner 做出）。rev3 中 restart 之前 / 之后的比例：

@@T|s2|### 3.2 Primary 2|3@@

Restart 之后，各方法减 baseline：

@@T|s2|### 3.2 Primary 2|4@@

Restart 之后，方法之间的对比：

@@T|s2|### 3.2 Primary 2|5@@

Restart 之前，各方法减 baseline：

@@T|s2|### 3.2 Primary 2|6@@

读法：restart 之后三种 τ source 的排序一致：ε = 0.45 最好，其次 ε = 1.5，equal-weight pool 和 random control 与 baseline 持平或更差。restart 之前，凡是带 “宽泛历史” 的 head 都远好于 baseline，equal-weight pool 最好，ε = 0.45 最差：这些预测来自上一个 segment 的 learner，mixture 里有任何历史都能 hedge。ε = 0.45 对 ε = 1.5 在 Primary 2 上的符号随 τ source 变（oracle 下好 0.011 到 0.013，wCUSUM 下差 0.026 到 0.028），原因就是这个检测延迟；restart 之后 ε = 0.45 在 6 个 cell 都更好（0.008 到 0.022）。

### 4.4 全部预测上，方法减它的 random control

- log score：M1 − rand:M1 为 −0.020 到 +0.016；e0.45:M1 − e0.45:rand:M1 为 −0.017 到 +0.041。
- RMSE：低 0.016 到 0.026（ε = 1.5）和 0.023 到 0.031（ε = 0.45），所有 CI 不含 0。
- CRPS：低 0.007 到 0.012。
- θ error：没有一致的改善（ε = 1.5：oracle τ 下好 0.005 到 0.013，detected τ 下差 0.007 到 0.009；ε = 0.45 的符号也是一半一半）。
- hard decision 下 control 明显更差：方法的 log score 比 control 高 0.015 到 0.40，RMSE 低 0.040 到 0.091。也就是说 mixture 把 “借错” 的代价封了顶。

### 4.5 ε = 0.45 的 RMSE 更低，是因为借对了还是因为借得少

把每次预测按 “strict 是否借 × tuned 是否借 × revisit / first visit” 分格，贡献加起来等于总差：

- 在 mixture 里不是因为借得少：两个 threshold 都借的 revisit batch 贡献 −0.0045 到 −0.0072；只有 ε = 1.5 借的 batch 在 revisit 上贡献 +0.002 到 +0.010（ε = 0.45 在那里吃亏），在 first visit 上约为 0。
- hard decision 下大约一半来自借得少：first visit 不借贡献 −0.008 到 −0.011，两者都借的 revisit batch 贡献 −0.007 到 −0.013，总差 −0.013 到 −0.026。
- random control 不能说明 ε = 0.45 “识别出了更好的历史”：选 entrance 这件事在两个 threshold 下值一样多（restart 之后两者之差 −0.0005 到 −0.010，6 个 CI 里 5 个含 0），其余的优势在两个 random control 之间也出现。所以优势与 ε = 0.45 的 pool 更小有关；是 “更小” 还是 “更近” 这轮实验分不开。

### 4.6 Retrieval accuracy（真实 label 只用于评估，方法不读）

Revisit 时，借来的 entrance 中属于正确 regime 的总权重：

@@T|s2|Total weight on entrances of the correct regime|0@@

（`M0` 列是 ε = 1.5 的 search，`e0.45` 是 strict；`rand`、`nomatch` 约 0.12，即随机水平。）最近的那个 entrance 属于正确 regime 的比例是 66% 到 76%。

First visit 时（regime 是新的，借到的全是别的 regime）仍然借历史的 search step 比例：

@@T|s2|Share of search steps at which history is borrowed although|0@@

每次借的 entrance 个数（first visit）：

@@T|s2|Share of search steps at which history is borrowed although|1@@

### 4.7 Interval 的 coverage 和宽度（restart 后前三次预测，nominal 0.90）

90% interval 的 coverage（水平值）：

@@T|s2|Coverage of the central 90% interval (levels)|0@@

90% interval 的宽度（3.29 × predictive sd，水平值）：

@@T|s2|Width of the 90% interval (levels)|0@@

读法：baseline 在任何地方都 under-cover（restart 后 0.79 到 0.82，全部预测 0.78 到 0.83）。recall mixture 是 0.87 到 0.91，interval 宽 10% 到 28%。random control 的 coverage 相同（0.87 到 0.90）。这就是需要 widened baseline 的原因。

### 4.8 另外两个因素（一次只改一个）

- **θ random walk 反射回 [0, 3]**：变化很小，不改变任何结论（baseline log score −0.014 到 +0.017；recall head 的 RMSE 低 0.003 到 0.014，θ error 低 0.006 到 0.084）。
- **pool 的权重用当前 segment 的全部 batch 的 likelihood**（`wseg`：pooled particle 的权重是 q_a · w_i · Π_b p(Y_b | X_b, θ_i)）：每个 cell 的 RMSE 都低 0.017 到 0.026，对两个 threshold 一样，对 equal-weight pool 也一样，所以不是 matching 的效应。log score：oracle τ 下 +0.03，BOCPD 下约 0，wCUSUM 下 −0.04 到 −0.05。

---

## 5. Slow drift 场景（30 seeds）

同样的 stream（segment 顺序、长度、design、噪声抽样都不变），每个 regime 的 a2 随全局时间缓慢漂移（每 1000 个 batch 移动 2.5，方向每个 regime 随机，反射回取值范围）。按 revisit gap 的四分位（≤ 32、≤ 71、≤ 144、更长），距上次访问的 a2 漂移中位数是 0.05、0.125、0.245、0.51；同一 regime 两次访问的 mean curve 距离中位数是 0.035 到 0.37（作为对比，不同 regime 之间大多相距 0.3 到 1.6）。指标：rev3 中 restart 之后的预测的 RMSE，gain = 方法减 baseline。

@@T|s2|All revisits:|0@@

读法：

- borrowing 的 gain 不随 revisit gap 缩小。oracle τ 下 drift 让 gain 总体减少 0.008 到 0.014，最短 gap 减得最多（0.017 到 0.025），最长 gap 不减（−0.001 到 +0.005）。
- 两个 threshold 在每个 gap 上都比 random control 好 0.026 到 0.068。
- 这个场景检验的是 “这个 regime 自己的历史过时了”，不是 “archive 里没有相近的东西”：有 drift 时，权重落在本 regime 自己的 entrance 上的比例随 gap 明显下降，最长 gap 时接近随机水平；但 archive 里有 10 个不断移动的 regime 的几十个 entrance，最近的那个通常仍然很近（oracle τ 下距离 0.03 到 0.11，detected τ 下至多 0.18），别的 entrance 顶替了上来。**“archive 里没有任何相近历史” 的场景还没有做**；在这个 simulator 里，让所有历史同时过时的操作（公共 offset、a3 漂移）会把很多 regime 的 θ* 推到另一个 mode，等于换了任务。

---

## 6. 为什么 “借什么历史都行”（对 step 2 逐条预测的事后分析，30 seeds，无新实验）

**原因 1：baseline 的 predictive 太窄，任何第二个 component 都在修 calibration。**

- baseline 的标准化残差平方 z² = ((y − mean) / sd)²（校准时应为 1）：restart 后前三次预测是 1.9 到 2.5；restart 之前（regime 已变但未检测到）是 5.9 到 11.6。
- 任何带历史的 mixture（matched、random、等权）都把 predictive sd 从 0.29 拉宽到 0.33 到 0.40，restart 后 z² 降到 1.1 到 1.5。
- 粗略的 Gaussian 近似：只把 baseline 的 sd 乘 1.3，restart 后 pointwise log score 就涨 0.13 到 0.25，而各种借历史的方法涨 0.14 到 0.31。
- 这与 Gneiting & Ranjan (2013) 一致：linear pool 天然 overdispersed，而 baseline underdispersed，所以混入什么都加分。

**原因 2：很大一部分 gain 在检测延迟期，那里只需要 hedge。**

- restart 之前的预测只占 7% 到 28%，却贡献了 log score gain 的 25% 到 60%（wCUSUM 下 0.66 里有 0.40）。
- 那时 local learner 还停在旧 regime，任何宽的历史 component 都比它好，equal-weight pool 最好。

**原因 3：θ weakly identified，历史传递的是 mean curve 而不是 θ。**

- 没有任何一种借法改善 θ。restart 后前三次预测的 θ error：baseline 0.19 到 0.23，ε = 1.5 为 0.21 到 0.33，ε = 0.45 为 0.19 到 0.29，random 0.19 到 0.33，equal-weight pool 0.27 到 0.42。
- 同一批预测里 |θ error| 与 RMSE 的相关只有约 0.3。预测由 y_s(x, θ) + δ(x) 共同决定，θ 错了 δ 可以补回来，这是 KOH 框架的 confounding（Brynjarsdóttir & O'Hagan 2014）。
- mixture 很快降低坏历史的权重：random control 的 recalled component 权重从约 0.71 降到 0.35 到 0.45（matched 的保持在 0.47 到 0.54）。借错的代价有上限，hedge 的收益却很大。

据此提出四个应对：(1) widened baseline；(2) 把 hedge 和 recall 拆成两个 component（local + strict recall + vague，对应 robust MAP prior，Schmidli et al. 2014）；(3) 按历史与当前数据的一致程度打折（power / commensurate prior；`wseg` 是这个方向）；(4) θ 与 δ 分开借的 ablation。(1)(2)(4) 已在下面的 pilot 里做了。

---

## 7. Pilot 的设计（5 validation seeds + 5 test seeds，6 个 cell）

- 系数 c **只在 validation seeds 1000 到 1004 上选**（6 个 cell 平均 log score 最高的 c），然后在 test seeds 0 到 4 上报告。
- 2×2 ablation（都在 ε = 0.45，search、选中的 entrance、权重 q、mixture 规则全部与方法相同，只改变 recalled learner 从 checkpoint 里拿什么）：
  - **θ + δ**：方法本身。
  - **只借 θ**：θ particles 与方法完全一样地从历史里合并抽样；δ 不带任何历史：用 local learner 当前的 support 和 kernel hyperparameters，从 prior（mean 0、kernel covariance）开始，用当前 segment 已有的 batch 在借来的 particles 下更新。
  - **只借 δ**：θ particles 和 weights 就是 local learner 自己的（restart 后从 prior 学的）；每个 local particle 按 q 分配到一个 entrance，取该 checkpoint 里 θ 最近的那个历史 particle 的 δ mean，连同那个 checkpoint 的 support、hyperparameters 和 covariance。注意：历史 δ 是在历史 θ 下拟合的，配上离所有历史 particle 都远的 local θ 时，构造上就是 mismatch。
  - **都不借**：baseline。
- 复现检查：pilot 里重跑的 `e0.45`、`e0.45:M1`、`nomatch`、`nomatch:M1` 与 30-seed 实验里同一 seed 的数字逐条 stream 完全一致（最大差 0）。

---

## 8. Pilot 结果（5 test seeds；区间宽，只用于定方向）

### 8.1 在 validation seeds 上选 c

@@T|pilot|## 0. Choice of the factor c|0@@

同样的 validation stream 上 baseline 是 −0.706。选出：widened baseline c = 1.5（1.5 与 1.75 接近，是内部极值）；local + wide c = 3；local + strict + wide c = 3。**后两个都落在 grid 上限**（只试了 1.5、2、3），更大的 c 可能更好。

### 8.2 Log score：各方法减 baseline（全部预测）

列名：`wide` = widened baseline（c = 1.5）；`local+wide` = LW（c = 3）；`M1 eps1.5`、`M1 eps0.45` = recall 的 M1 mixture；`pool M1` = equal-weight pool；`random M1` = ε 0.45 的 random-history control；`loc+strict+wide` = M3w（c = 3）；`loc+strict+pool` = M3p。

@@T|pilot|### 1.1 Against the baseline|0@@

带历史的 mixture 减 widened baseline：

@@T|pilot|### 1.2 History mixtures against the widened baseline|0@@

减 local + wide，以及三 component 减两 component：

@@T|pilot|### 1.3 Against the local + wide mixture|0@@

同样的对比，只看 restart 后前三次预测（det3）：

@@T|pilot|### 1.4 The same as 1.3|0@@

读法：

- widened baseline（不用任何历史）拿到 +0.12 到 +0.55，是同样 5 个 seed 上 M1（ε = 1.5）gain 的 52% 到 65%。
- local + wide（不用任何历史，权重自适应）拿到 +0.26 到 +0.82。与 equal-weight pool 的 M1 相比：oracle 和 BOCPD τ 下持平（差 −0.008 到 +0.032，CI 含 0），wCUSUM τ 下 pool 仍高 0.09 到 0.11。它比 ε = 0.45 的 M1 高 0.08 到 0.33。
- **local + strict + wide 在 6 个 cell 都是最好的**：比 local + wide 高 +0.079 到 +0.183，6 个 CI 都不含 0；比 widened baseline 高 +0.22 到 +0.44；比 baseline 高 +0.34 到 +0.95。
- 只看 restart 后前三次预测，strict recall 相对 local + wide 的增量更大（+0.15 到 +0.25）。
- vague component 换成 history pool（M3p）在 oracle 和 BOCPD τ 下 log score 略低于 M3w，wCUSUM 下持平。

### 8.3 点预测精度：rev3 上的 rmse_f（Primary 2）

widened baseline 和 local + wide 的 mean 与 baseline 相同，差为 0，不列。前 6 列是减 baseline，后 2 列是减 `M1 eps0.45`。

@@T|pilot|### 2.1 rmse_f on rev3|0@@

只看 restart 之后：

@@T|pilot|### 2.2 rmse_f on rev3 after the restart|0@@

读法：三 component mixture 保留了 strict recall 的 RMSE gain（−0.029 到 −0.067），只比两 component 的 ε = 0.45 mixture 差 0.002 到 0.006。equal-weight pool 和 random control 在 restart 之后没有 RMSE gain。vague component 用 history pool 时（M3p），在 detected τ 的 restart 之前有额外的 RMSE gain（rev3 上比 ε = 0.45 的 M1 再低 0.023 到 0.054），restart 之后没有。

### 8.4 Coverage 和 predictive sd（水平值，全部预测，nominal 0.90）

@@T|pilot|### 3.1 Coverage of the central 90% interval, all forecasts|0@@

@@T|pilot|### 3.3 Mean predictive sd|0@@

读法：baseline 0.76 到 0.83；widened baseline 0.86 到 0.91；local + strict + wide 0.895 到 0.907，最接近 nominal，而它的 predictive sd（0.39 到 0.44）比 local + wide（0.42 到 0.47）更小。

### 8.5 2×2 ablation：M1 mixture（ε = 0.45）

前 3 列是减 baseline（什么都不借），后 2 列是减 “两个都借”。

Log score，全部预测：

@@T|pilot|### 5.1 ls_joint, all forecasts|0@@

rmse_f，rev3（Primary 2）：

@@T|pilot|### 5.2 rmse_f on rev3 (primary 2)|0@@

rmse_f，全部预测：

@@T|pilot|### 5.4 rmse_f, all forecasts|0@@

θ error，全部预测：

@@T|pilot|### 5.5 theta error|0@@

### 8.6 2×2 ablation：hard decision（recalled learner 直接替换 local）

Log score，全部预测：

@@T|pilot|### 4.1 ls_joint, all forecasts|0@@

rmse_f，rev3：

@@T|pilot|### 4.2 rmse_f on rev3 (primary 2)|0@@

读法（8.5 和 8.6）：

- **只借 δ ≈ 两个都借**。M1 下 log score 相差 −0.004 到 −0.011（6 个 CI 都含 0），rev3 的 RMSE 相差 −0.010 到 +0.004。hard decision 下 log score 相差 −0.006 到 −0.054，RMSE 相差 −0.009 到 +0.008。
- **只借 θ ≈ 什么都不借**。M1 下 log score 只有 +0.02 到 +0.09，rev3 的 RMSE 只有 −0.001 到 −0.012；hard decision 下 log score 为 −0.05 到 +0.02。
- 事先担心的 mismatch（历史 δ 配 local θ）没有表现出来。
- “只借 δ” 的 θ error 按构造等于 baseline（θ 就是 local 的）；“两个都借” 和 “只借 θ” 的 θ error 与 baseline 基本没有差别（M1 下 12 个 CI 里 10 个含 0，另外 2 个是 BOCPD reset 下好 0.014 和 0.016）。也就是说，借来的 θ particles 既不改善预测，也基本不改善 θ。

---

## 9. Caveat 和尚未解决的问题

**统计和设计上的 caveat**

1. Pilot 只有 5 个 test seed（30-seed 的结果是第 3 到 6 节）。方向在 6 个 cell 一致，但区间宽，不能当结论；准备把 widened baseline、local + wide、local + strict + wide、只借 δ 扩到 30 seeds。
2. local + wide 和 local + strict + wide 的 c 选在 grid 上限 3，扩之前要先在 validation seeds 上加大 grid。widened baseline 的 c = 1.5 是全局一个数，没有按 τ source 分别选。
3. widened baseline 只放大每个 particle 的 conditional covariance，不放大 particle mean 之间的 spread，所以总的 predictive sd 的放大倍数略小于 c。
4. “只借 θ” 这一格里，δ 用的是 local learner 当前的 hyperparameters 重新拟合，不是完全独立的一条 learner；“只借 δ” 用最近 θ 配对。这两个构造都是我们的选择，别的构造可能给出不同的数。
5. ε = 1.5 是按 validation log score 选的，而 log score 奖励的主要是 width / hedge，所以这个 “tuned” threshold 实际上选中了 hedge。ε = 0.45 不是 validation 选的。
6. 两个 primary metric 是在 random control 跑 test seed 之前固定的，但当时已经看过 step 1 在同样 seed 上的 M1、e0.45:M1、nomatch:M1 的结果。
7. Slow drift 场景没有检验 “archive 里完全没有相近历史”。

**θ 的可识别性**

8. Simulator 是 sin(5θx) + 5x，真实系统是 a1 x cos(a2 x) + 5x，a1 最大到 3。discrepancy 的量级与 simulator 的 θ 相关项相当甚至更大，θ* 只是 L2 projection，且 likelihood 在 θ ≈ 0 附近有第二个 mode。所以 “recall 不改善 θ” 可能是这个 simulator 的性质，而不是 recall 的一般性质。还没有做 δ ≡ 0 或 θ 可识别的对照。
9. PF 的 weight 是 discrepancy-free 的，θ posterior 实际上是 simulator-only 的 posterior；这本身就让 θ 和 δ 的角色分得很开（θ 负责 simulator 能解释的部分，δ 吸收其余全部）。

**“借的是 δ” 在 digital twin / KOH 语境下的隐患（讨论，不是实验结果）**

10. θ 失去物理意义：如果预测靠 δ 补，θ 可以任意偏，twin 学到了什么物理说不清（Brynjarsdóttir & O'Hagan 的 confounding）。
11. δ 不能外推：δ 是数据驱动的 GP，只在见过的 x 范围内可靠。现在 x 固定在 [0, 1]，看不出这个问题。
12. 可能掩盖 changepoint：借来的 δ 很灵活时会吸收新 regime 的偏差，detector 可能更迟钝。目前 recall 不反馈给 detector（detector 只看 local learner），所以这轮实验里不存在这个效应，但一旦把 recall 接进 detector 就需要测检测延迟。
13. 历史 δ 会过时：设备老化主要体现在 δ 上。slow drift 场景里 gain 没有随 gap 缩小，但那是因为别的 entrance 顶替了，不能说明过时的 δ 无害。

**想请审阅者判断的问题**

- A. 论文的主张应该怎么写？候选：“recall 传递的是 discrepancy 修正后的 predictive function，而不是 θ；它的净贡献是在校准过的 baseline 之上的点预测精度（revisit 后 RMSE）和约 +0.1 到 +0.2 nats/point 的 log score”。这个主张够不够，还是必须补 θ 可识别的设定？
- B. 对照是否充分：widened baseline（validation 上选一个全局 c）加 local + wide mixture，够不够回应 “收益只是 calibration”？是否需要更强的 calibration 对照（比如按 restart 后的 batch 序号分别选 c，或 online 的 variance inflation）？
- C. 主方法应该是两 component 的 M1（ε = 0.45）还是三 component（local + strict + wide）？三 component 更好但多一个 c。
- D. 既然只借 δ 就够，是否应该把方法改成 “只借 δ、θ 永远用 local”？这样更简单，也避免把历史 θ 的 mode 带进来；但第 10 到 13 条的隐患会更突出。
- E. 借来的 δ 要不要打折（power prior / commensurate prior），以及怎样设计一个能看出 “δ 过时” 或 “δ 外推失败” 的场景。
- F. 检测延迟期的 hedge 应该归给 recall，还是单独归给 vague component 并在论文里分开报告。

---

## 10. 参考文献（分析中用到的）

- Brynjarsdóttir & O'Hagan (2014), Learning about physical parameters: the importance of model discrepancy.
- Gneiting & Ranjan (2013), Combining predictive distributions.
- Gneiting, Balabdaoui & Raftery (2007), Probabilistic forecasts, calibration and sharpness.
- Schmidli et al. (2014), Robust meta-analytic-predictive priors.
- Hobbs et al. (2011), Hierarchical commensurate and power prior models.
- Adams & MacKay (2007), Bayesian online changepoint detection.
