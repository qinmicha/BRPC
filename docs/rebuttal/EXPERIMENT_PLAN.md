# BRPC NeurIPS 2026 Rebuttal — 实验计划（给另一台机子执行）

> 目标：把 **2PbJ（3, conf 4，borderline reject，翻分关键票）** 拉到 5/6，巩固 **z7XS（4, conf 2）**，保住 **PdbZ（5, conf 4）**。
> 本文件是「作战地图」。另一台机子上的 Claude 按**优先级顺序**执行，**每完成一个实验组就向用户汇报进度和结果，等用户看后再继续 / 叫停**。
> 先用 **5 seeds** 快跑；用户确认方向对、时间足够后再跑**满规模**（synthetic 25 seeds / plantsim 10 seeds）。

---

## 0. 运行前置说明（务必先读）

### 0.1 环境与解释器
- 本仓库 README/文档里的命令写作 `conda run -n BRPC python ...`。**本机没有 `BRPC` env**，历史上用 `jumpGP` 兜底。
- 另一台机子请先配好环境（`environment.yml` 或 `pip install -e .` + torch/gpytorch/joblib/pandas/openpyxl）。
- **下文命令一律写 `python`**。执行时替换为你的解释器，例如：
  - `conda run -n BRPC python -m ...`，或
  - `conda run -n jumpGP python -m ...`，或
  - 直接 `python -m ...`（venv 已激活时）。
- 有 GPU 更快，但实验以粒子/GP 线性代数为主，CPU 也能跑（论文 CPU 亦可）。

### 0.2 数据自足性（已验证）
plantsim 用 `--csv physical_data.csv` 可**完全脱离**外部 `PhysicalData_v3` 目录（`StreamClass._use_csv` 路径，见 `calib/v3_utils.py:97,119`）。跑 plantsim 所需文件均已在 repo 且已 tracked：
- `physical_data.csv`、`factory_aggregated.npz`、`nn_std.bundle.joblib`、`nnz.bundle.joblib`、`lhs_dataset_v2.xlsx`、`rcam_stream_windjump.csv`
- **务必用 `--csv physical_data.csv`，不要用 `--data_dir`**（后者指向本机绝对路径，别的机子没有）。

### 0.3 CLI 陷阱
- `run_synthetic_cpd_suite` 的参数是**下划线**：`--seed_count`、`--num_particles`（README 里写的连字符版本是错的）。
- `run_plantSim_v3_std` 用 `--profile cpd_ablation_plus` 才有完整论文方法集；`core` 只有一个方法。

### 0.4 输出与聚合
所有 runner 都会记录 `runtime_sec` 并把 per-run 指标聚合成 `summary/*.csv`（见 Explore 报告 §5）。每个实验组末尾给出**汇总产物路径**，汇报时把对应 `*_summary.csv` 关键行贴给用户即可。

### 0.5 复用已有结果
`figs/paper_markov_q_rerun_20260527/`（5 seeds）已有主表 synthetic + plantsim 结果（方法名 `B-BRPC-E-new-k3e-02` 等），可作为「现状基线」直接对照，新 baseline 只需补跑并 merge。

---

## 1. 评审要求 → 实验 映射总表

| # | 评审要求（谁提的） | 是否已在附录 | 本计划动作 |
|---|---|---|---|
| **A** | 投影校准 **+ reset** 基线（oracle / detected / BOCPD 分段），证明「提升 ≠ 只靠 reset」（**2PbJ，翻分关键**） | ❌ 未作为干净基线 | **新增 3 个基线**（零件已在，需接线） |
| **B** | 在线**判别式感知滤波**基线（有显式 discrepancy 状态、**无投影更新**），隔离投影可辨识性的贡献（**2PbJ**） | ~ F.6 WardPF+BOCPD（联合，无显式 δ 状态） | **JointEnKF**（现成）+ WaldPF，整合进主对照 |
| **C** | 更多在线校准基线：**多窗口 BC + discounted/forgetting BC**（**z7XS**） | ❌（仅 BC80） | 多窗口（1 行改动）+ discount 变体（新写） |
| **D** | 敏感性扩展：**tempering η、transition noise、GP 核超参**（**2PbJ, z7XS**）；F.8 现只扫了 restart 超参 | ~ F.8（仅 restart） | 新增/扩展敏感性扫描 |
| **E** | restart 在纯 drift 下是「误报」还是「有益的记忆重置」（**2PbJ, PdbZ**） | 部分（BRPC-F vs B/C-BRPC-F 数字在，但没成框架） | **重构解读 + 一个干净消融**（多为复用+改写，少量补跑） |
| **T** | 理论范围：tracking 只是「给定残差序列的条件结论」，非 θ,δ 联合（**2PbJ**） | ✅ 新 **SOCO 理论**给出联合 response-oracle + tracking 界（含校准误差项 E²_θ,t,R） | **纯写作**（rebuttal + 附录），无需实验 |
| **S** | 可扩展性 / 比 EnKF 慢两个数量级，主文诚实讨论（**PdbZ, z7XS**） | ✅ F.2/F.4/F.10 有 | **纯写作**（引用 F.4 + Table 5 runtime） |
| **J** | θ/δ 分离的正当性（计算论证 + 实验支撑）（**PdbZ, z7XS**） | 部分（D.1 可辨识性 + F.6） | 用 **B 的结果 + F.6** 论证（写作为主） |

---

## 2. 优先级与执行顺序

> **按此顺序跑，每组一个汇报点。** 理由 = 翻 2PbJ 分数的杠杆 × 可行性。

| 优先级 | 实验组 | 为什么这个顺序 | 预估工作量 |
|---|---|---|---|
| **P1** | **A：投影校准 + reset 基线** | 2PbJ 明确说这是能改评分的关键；直接证明核心卖点 | 接线中等，跑中等 |
| **P2** | **B：JointEnKF / 非投影判别式滤波** | 2PbJ 第二个点名基线；**runner 现成，几乎零接线**，最快出结果 | 接线小，跑小 |
| **P3** | **C：多窗口 + discounted BC** | z7XS 的主要要求；多窗口极便宜，discount 需新写 | 接线中等，跑小 |
| **P4** | **D：敏感性扩展（η/noise/GP 核）** | 稳健性补强；5 seeds 足够 | 接线中等，跑中等 |
| **P5** | **E：restart-in-drift 解读消融** | 多为复用现有数字 + 改写，少量补跑 | 接线小，跑小 |

> 每组内部：**先接线 → 跑 smoke（1 seed）验证不崩 → 跑 5 seeds → 汇报**。用户放行后再进入下一组或补满规模。
> T/S/J 是纯写作项，已写进 `REBUTTAL_DRAFT.md`，无需另一台机子跑。

---

## 3. 逐组详细执行说明

### P1 — A：投影校准 + reset 基线（翻分关键）

**回应对象**：2PbJ Weakness 3 / Question 1 —「gains 是否只来自 reset？请加 BPC on oracle / detected / BOCPD-reset segments」。

**假设与预期结论**（rebuttal 要论证的）：
> BRPC 的**在线递归**投影更新，优于「每段重新静态拟合投影校准」。即使给静态 BPC **oracle 真值分段**，BRPC（B-/C-BRPC-E）在 θ-RMSE / Response-RMSE / y-CRPS 上仍应**相当或更好**，且计算上远便宜（静态每段重拟合很贵）。→ 证明提升来自「投影可辨识 + 递归贝叶斯记忆」，不是单纯 reset。

**现成零件**（`calib/run_synthetic_suddenCmp_tryThm.py`）：
- `meta["type"]=="bpc"`（**1204 行**）：滑窗静态投影校准（W=80，无 reset）= "projected calibration, no reset"。
- `meta["type"]=="bpc_bocpd"`（**1271 行**）：`StandardBOCPD_BPC`，BOCPD 检测分段、每段静态 BPC = "projected calibration + detected reset"。
- 底层类：`calib/bpc.py`（`BayesianProjectedCalibration`）、`calib/bpc_bocpd.py`（`StandardBOCPD_BPC`）、`calib/projected_calibrator.py`。

**接线改动（3 处）**：
1. **注册 3 个方法** —— 在 `calib/run_synthetic_cpd_suite.py` 的 `build_method_specs()`（append 到 ~398 行 BC 附近）加：
   ```python
   MethodSpec(run_key="BPC-seg-none",   method="BPC-seg-none",   family="BPC-seg", cpd="None",   meta=dict(type="bpc", window_size=80)),
   MethodSpec(run_key="BPC-seg-detect", method="BPC-seg-detect", family="BPC-seg", cpd="BOCPD",  meta=dict(type="bpc_bocpd")),
   MethodSpec(run_key="BPC-seg-oracle", method="BPC-seg-oracle", family="BPC-seg", cpd="Oracle", meta=dict(type="bpc_oracle")),
   ```
   （遵守 `AGENTS.md`：新增显式命名变体，不改旧路径。）
2. **新增 `bpc_oracle` dispatch 分支** —— 在 `run_synthetic_suddenCmp_tryThm.py` 复制 `type=="bpc"` 分支（1204–1268）为 `type=="bpc_oracle"`，把「滑窗 W」换成「按 stream 的真值 changepoint（`stream.seg_history` / `cp_batches`）在**每段起点重置** `X_hist/y_hist`」，段内累积、跨段清空后重拟合 `BayesianProjectedCalibration`。真值分段可从 stream 拿（sudden/mixed 场景已记录 `cp_batches`，见 `_tmp_inspect_cpd_events.py`）。
3. **确认 `bpc` 分支能被 cpd_suite 调到**：cpd_suite 通过底层 runner 的 dispatch 执行 `meta["type"]`；`bpc`/`bpc_bocpd` 已实现，`bpc_oracle` 新增后同理。若 cpd_suite 的 `run_one_*` 不直接支持这些 `type`，则改在 `run_synthetic_suddenCmp_tryThm.py --profile main/ablation` 里注册（它原生支持这些 type，只是方法 dict 里注释掉了——见该文件方法列表，取消注释并改名即可）。

> **接线判断**：优先在 **`run_synthetic_suddenCmp_tryThm.py`** 里跑（它原生 dispatch 这些 type）。cpd_suite 若不通就退回 sudden runner。执行前先 grep 该文件里被注释的 `"bpc"` / `"bpc_bocpd"` 方法登记项，取消注释、改用新名。

**运行命令**（sudden runner 路线；先 smoke 再 5 seeds）：
```bash
# smoke（1 seed，验证 3 个新基线不崩）
python -m calib.run_synthetic_suddenCmp_tryThm --profile ablation --debug --out_dir figs/rebuttal/A_bpc_seg_smoke

# 5 seeds（sudden + mixed 是有 annotated cp 的场景，最能体现 reset 对照）
python -m calib.run_synthetic_suddenCmp_tryThm --profile ablation --out_dir figs/rebuttal/A_bpc_seg_5seed
```
若走 cpd_suite 路线（推荐，指标聚合更规整）：
```bash
python -m calib.run_synthetic_cpd_suite --scenario all --seed_count 5 --num_particles 1024 \
  --methods BPC-seg-none BPC-seg-detect BPC-seg-oracle B-BRPC-E C-BRPC-E B-BRPC-RRA BC \
  --out_dir figs/rebuttal/A_bpc_seg_5seed
```

**满规模**：`--seed_count 25`。

**验收标准**：得到一张表，列 = {BPC-seg-none, BPC-seg-detect, BPC-seg-oracle, B-BRPC-E, C-BRPC-E, B-BRPC-RRA}，行 = {drifting, sudden, mixed}，指标 = θ-RMSE / y-RMSE / y-CRPS / runtime。**期望：即便 oracle 分段，静态 BPC 也不优于 B-/C-BRPC-E，且 runtime 高一截。**

**产物**：`figs/rebuttal/A_bpc_seg_5seed/summary/*.csv`。**汇报**：贴 3 场景 × 上述方法的 θ-RMSE / y-RMSE / runtime。

---

### P2 — B：JointEnKF / 非投影判别式滤波基线

**回应对象**：2PbJ Question 2 —「加一个有显式 GP discrepancy 状态、但无投影更新的粒子/滤波基线，隔离投影可辨识性的贡献」。

**假设与预期结论**：
> JointEnKF 把 θ 和 discrepancy 系数**联合**更新（同一次同化里，残差可被归因到参数移动或 bias），会出现 F.6 描述的「参数被拉去解释 bias」的可辨识性问题；因此其 θ-RMSE / y-RMSE 应显著差于 BRPC。→ 证明提升来自**投影可辨识**，不只是「在线建 discrepancy」。

**现成 runner（几乎零接线）**：
- synthetic：`tools/run_1d_joint_enkf_synthetic.py`（args：`--scenarios --seed_count --n_ensemble --out_dir`，写 `method="EnKF"` + `runtime_sec`）。
- plantsim：`tools/run_plantsim_joint_enkf.py`（`--modes --seed_count --n_ensemble --csv --out_dir`）。
- 实现：`calib/joint_enkf.py`（状态 `z=[theta, beta_0..beta_{q-1}]`，RBF-basis discrepancy `b(x)^Tβ`，θ 与 β 一起 EnKF 更新——正是「联合判别式滤波」）。

**接线**：基本无。只需确保 output schema 能和 cpd_suite 的 summary 合并（列名 `theta_rmse/y_rmse/y_crps/runtime_sec` 已一致）。

**运行命令**：
```bash
# synthetic，5 seeds
python -m tools.run_1d_joint_enkf_synthetic --scenarios all --seed_count 5 --n_ensemble 512 \
  --out_dir figs/rebuttal/B_enkf_syn_5seed
# plantsim，5 seeds（务必 --csv）
python -m tools.run_plantsim_joint_enkf --modes 0 1 2 --seed_count 5 --n_ensemble 512 \
  --csv physical_data.csv --out_dir figs/rebuttal/B_enkf_ps_5seed
```
**满规模**：synthetic `--seed_count 25`，plantsim `--seed_count 10`。

**（可选）WaldPF 对照**：主表已有 `B-WaldPF` / `DA(paper_pf)`（判别式感知联合 PF，δ 被解析边缘化）。汇报时把 EnKF 与 WaldPF 并列，作为「两种非投影判别式滤波」。

**验收标准**：EnKF（+ WaldPF）在 synthetic 三场景 + plantsim 三模式上，θ-RMSE / y-RMSE 明显劣于 B-/C-BRPC-E。**汇报**：贴 EnKF vs B-BRPC-E vs C-BRPC-E 对照，并引用 F.6 的解释。

---

### P3 — C：多窗口 BC + discounted/forgetting BC

**回应对象**：z7XS Question 1 —「多窗口 BC、discounted/forgetting-factor BC」。

**假设与预期结论**：
> 不同窗口在 drift（大窗好）与 sudden（小窗好）之间此消彼长，没有单一窗口能兼顾；discount BC 略好于固定窗但仍受可辨识性与非投影所限。→ 证明 BRPC 的**自适应记忆 + restart**比「调窗口/加遗忘」更稳。

**现成 / 接线**：
- 多窗口：`type="bc"` 的 dispatch 目前**硬编码 window=80**（`run_synthetic_suddenCmp_tryThm.py:1438`）。改成读 `meta.get("window_size", 80)`（1 行），再在 cpd_suite 注册 `BC-40 / BC-80 / BC-160`：
  ```python
  MethodSpec(run_key="BC-40",  method="BC-40",  family="BC", cpd="None", meta=dict(type="bc", window_size=40)),
  MethodSpec(run_key="BC-80",  method="BC-80",  family="BC", cpd="None", meta=dict(type="bc", window_size=80)),
  MethodSpec(run_key="BC-160", method="BC-160", family="BC", cpd="None", meta=dict(type="bc", window_size=160)),
  ```
- discounted BC：新增 `type="bc_discount"` 分支（复制 `bc` 分支），把「硬窗口截断」换成对历史样本的**指数遗忘权重** `w_k ∝ γ^(age_k)`（在 `KOHSlidingWindow` 里给 likelihood 加权，或对历史观测做加权 refit）。`γ ∈ {0.90, 0.97}`。注册 `BC-disc-0.97` 等。
- 高维 runner 里多窗口是现成 CLI：`--bc_window_batches`（`run_synthetic_highdim_projected_diag.py:1272`），可作交叉验证。

**运行命令**：
```bash
python -m calib.run_synthetic_cpd_suite --scenario all --seed_count 5 --num_particles 1024 \
  --methods BC-40 BC-80 BC-160 BC-disc-0.90 BC-disc-0.97 B-BRPC-E C-BRPC-E \
  --out_dir figs/rebuttal/C_bc_variants_5seed
```
**满规模**：`--seed_count 25`。

**验收标准**：一张 BC(窗口/遗忘) × 场景表，显示窗口权衡与 BRPC 的优势。**汇报**：贴表。

---

### P4 — D：敏感性扩展（tempering η / transition noise / GP 核超参）

**回应对象**：2PbJ Question 4 + Limitation 2；z7XS Question 2。F.8 只扫了 restart 超参，这里补**模型侧**超参。

**假设与预期结论**：
> 主结论（B-BRPC-E 高 recall 但过 restart、C-BRPC-E 更稳、RRA 在 jump-dominated 最好）在 η（`delta_bpc_lambda`）、PF transition noise（`random_walk_scale`）、GP 核 lengthscale/variance/nugget 的合理范围内**定性稳定**；给出可操作调参区间。

**现成 / 接线**：
- tempering：`--delta_bpc_lambda`（CLI 现成，cpd_suite:938）。扫 `{0.5, 1.0, 2.0, 4.0}`。
- transition noise：`PFConfig.random_walk_scale`（config，非 CLI）。扫 `{0.05, 0.1, 0.2}` —— 需在 cpd_suite 加一个 `--random_walk_scale` 直通到 `PFConfig`（约 3 行），或写一个薄编排脚本 `tools/run_rebuttal_model_sensitivity.py` 循环覆盖 config 后调用单方法运行。
- GP 核：`DeltaKernelConfig.lengthscale/variance/noise`（config）。扫 lengthscale `{0.5,1.0,2.0}`、variance `{0.01,0.1}`。同样走薄编排脚本覆盖 config。
- 参考现有：`tools/run_synthetic_representative_sensitivity.py`（已扫 restart 超参，可仿其结构扩展模型超参）。

**推荐做法**：新建 `tools/run_rebuttal_model_sensitivity.py`，对 B-BRPC-E 与 C-BRPC-E，在 **sudden + mixed**（5 seeds）上按上述网格逐一覆盖 config 跑，输出 `range`（min–max）而非逐行（照 F.8 风格）。

**运行命令**（示例，脚本落地后）：
```bash
python -m tools.run_rebuttal_model_sensitivity --scenarios sudden mixed --seed_count 5 \
  --num_particles 1024 --methods B-BRPC-E C-BRPC-E \
  --eta_grid 0.5 1.0 2.0 4.0 --rwscale_grid 0.05 0.1 0.2 \
  --lengthscale_grid 0.5 1.0 2.0 --variance_grid 0.01 0.1 \
  --out_dir figs/rebuttal/D_model_sensitivity_5seed
```

**验收标准**：一张「超参 → 指标 range」表（照 Table 9 风格），显示定性稳定。**汇报**：贴 range 表。

---

### P5 — E：restart-in-drift 解读（误报 vs 有益记忆重置）

**回应对象**：2PbJ Question 5 + Limitation 3；PdbZ「restart 选择缺乏指导原则」。

**假设与预期结论**：
> 纯 drift 下的 restart **不是误报**，而是**有益的记忆重置**：证据 = 关掉 restart（BRPC-F / BRPC-E，single_segment）时 drift 的 y-RMSE 显著变差（Table 5：drifting 下 BRPC-F y-RMSE=1.160 vs B-BRPC-F=0.484）。restart 在 drift 下起「自适应记忆控制」作用，与「changepoint 检测」是两个不同用途，restart-count 在无 annotated cp 的 drift 场景不应按检测指标解读。

**现成数据**：Table 5/6 已含 BRPC-F(无 restart) vs B-/C-BRPC-F(有 restart) 的 drift 对照，**大部分是复用+重新框定**。

**补充消融（可选，便宜）**：在 drifting 场景，对 {BRPC-E(no restart), B-BRPC-E, C-BRPC-E} 报告 y-RMSE / y-CRPS / restart-count，并加一个「restart 有益性」指标：restart 后一窗内 y-RMSE 相对不 restart 的改善。
```bash
python -m calib.run_synthetic_cpd_suite --scenario slope --seed_count 5 --num_particles 1024 \
  --methods BRPC-E B-BRPC-E C-BRPC-E BRPC-F B-BRPC-F C-BRPC-F \
  --out_dir figs/rebuttal/E_restart_in_drift_5seed
```

**验收标准**：drift 下「有 restart」的 y-RMSE ≤「无 restart」，量化 reset 收益。**汇报**：贴 drift 对照 + 结论一句话。

---

## 4. 纯写作项（本机已完成，无需另一台机子跑）

- **T（理论范围）**：`REBUTTAL_DRAFT.md` 已用**新 SOCO 理论**（`docs/paper/SOCO (4).pdf` → 联合 response-oracle 界 `sup|ζ̂−ζ| ≤ E_θ,t + G_{Z,t}E_δ,t + α_Z` + tracking 界含校准误差项 `E²_θ,t,R`）回应 2PbJ「只是条件于残差」。承认原 Theorem 1 是条件结论，新界把校准不确定性显式纳入。
- **S（可扩展性）**：诚实讨论 —— 引用 F.4 复杂度 + Table 5 runtime（EnKF≈0.24s vs B-BRPC-E≈39s，约两个数量级），承认代价，指出 fixed-support + wCUSUM 是可扩展路线（F.10 高维诊断支撑），并把该讨论提到主文。
- **J（θ/δ 分离）**：用 B（EnKF/WaldPF）结果 + F.6 + D.1 可辨识性论证分离的必要性（计算 + 可辨识双重理由）。

---

## 5. 汇报节奏（给另一台机子的 Claude）

按 **P1→P2→P3→P4→P5** 顺序。每组：
1. 接线（改动小，遵守 `AGENTS.md`：新增显式命名变体、不改旧路径、更新 `rolled_cusum_modeling_workdoc.md`）。
2. `py_compile` + 1-seed smoke。
3. 5-seed 跑。
4. **向用户汇报**：贴关键 summary CSV 行 + 一句话结论 + 是否符合预期。**停下等用户**决定：进下一组 / 补满规模 / 调整。

> 不要一次把 5 组全跑完再汇报。用户要逐组看进度和结果。

## 6. 最终汇总

全部（或用户选定子集）跑完后，把各组 `figs/rebuttal/*/summary/*.csv` 汇总进 `docs/rebuttal/RESULTS.md`（新建），并回填 `REBUTTAL_DRAFT.md` 里标 `[TODO:number]` 的数字。
