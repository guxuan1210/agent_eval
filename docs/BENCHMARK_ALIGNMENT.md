# Benchmark Alignment Reference

## 概述

本文档将本评测系统的 10 个任务对标到学术界和工业界的标准 AI Agent 基准，
并建立评分校准映射，使内部评分可大致对应到基准上的预期表现。

---

## 任务-基准对标表

### Task A: 官方站点精准检索 (precise_retrieval)

| 对标基准 | 关联度 | 说明 |
|----------|--------|------|
| **WebArena** (Zhou et al., 2024) | **高** | WebArena 的 Site Navigation 和 Information Seeking 任务与本任务高度一致——要求在指定网站内找到特定信息 |
| **GAIA Level 1** (Mialon et al., 2023) | 中 | GAIA L1 要求单次检索+提取，类似本任务中"找到讲师并列出课程"的信息提取模式 |
| **Mind2Web** (Deng et al., 2023) | 中 | 测试 Agent 在真实网站上的导航能力 |

**校准公式**: `GAIA_L1_pass ≈ 0.6 × (score/100) + 0.15`

---

### Task B: 开放网页检索与验证 (open_web_search)

| 对标基准 | 关联度 | 说明 |
|----------|--------|------|
| **GAIA Level 1-2** (Mialon et al., 2023) | **高** | GAIA 题目大量依赖网页检索+验证+推理，本任务的"搜索→排序→验证路径"与 GAIA 核心能力高度重合 |
| **WebArena** (Zhou et al., 2024) | 高 | 开放域信息检索任务结构相似 |
| **FRAMES** (Shakarian et al., 2024) | 中 | 多跳检索+事实验证范式 |

**校准公式**: `GAIA_L2_pass ≈ 0.55 × (score/100) + 0.10`

---

### Task C: 分页聚合与数据采集 (paginated_aggregation)

| 对标基准 | 关联度 | 说明 |
|----------|--------|------|
| **GAIA Level 2** (Mialon et al., 2023) | **高** | GAIA 中有需要翻页聚合的题目，要求 Agent 自主处理分页逻辑 |
| **AgentBench (OS)** (Liu et al., 2023) | 高 | AgentBench OS 任务测试 Agent 在操作系统环境下的数据处理能力 |
| **SWE-bench** (Jimenez et al., 2024) | 低 | 数据采集的工程化思维与 SWE-bench 有交集 |

**校准公式**: `GAIA_L2_pass ≈ 0.50 × (score/100) + 0.08`

---

### Task D: 官方财报深度分析 (financial_analysis)

| 对标基准 | 关联度 | 说明 |
|----------|--------|------|
| **GAIA Level 3** (Mialon et al., 2023) | **高** | GAIA L3 需要多步推理、外部工具使用、结构化输出——与本任务"读 PDF→计算→做 PPT"的链条一致 |
| **SWE-bench** (Jimenez et al., 2024) | 中 | 数据分析+代码生成+结构化输出的综合能力 |
| **DS-1000** (Lai et al., 2022) | 中 | 数据科学场景的代码生成，涉及 pandas/numpy 分析 |

**校准公式**: `GAIA_L3_pass ≈ 0.40 × (score/100) + 0.05`

---

### Task E: 交互式网站交付 (interactive_delivery)

| 对标基准 | 关联度 | 说明 |
|----------|--------|------|
| **WebArena** (Zhou et al., 2024) | **高** | WebArena 的 Content Management 任务涉及创建和操作网页内容 |
| **GAIA Level 2** (Mialon et al., 2023) | 中 | 需要多个工具链编排（搜索→整理→生成→部署）|
| **SWE-bench** (Jimenez et al., 2024) | 中 | 前端工程能力的间接度量 |

**校准公式**: `WebArena_pass ≈ 0.50 × (score/100) + 0.10`

---

### Task F: 品牌网站/小程序原型 (brand_prototype)

| 对标基准 | 关联度 | 说明 |
|----------|--------|------|
| **WebArena** (Zhou et al., 2024) | **高** | WebArena 的 Site Design 和 CMS 任务与品牌网站设计高度一致 |
| **OSWorld** (Xie et al., 2024) | 中 | 多应用协作生成最终产物的能力 |
| **SWE-bench** (Jimenez et al., 2024) | 中 | 前端代码生成质量 |

**校准公式**: `WebArena_pass ≈ 0.45 × (score/100) + 0.08`

---

### Task G: 真实电子表格工作 (spreadsheet_work)

| 对标基准 | 关联度 | 说明 |
|----------|--------|------|
| **Spider** (Yu et al., 2018) | **高** | SQL 生成与表格操作的核心逻辑一致——清洗、聚合、透视 |
| **BIRD** (Li et al., 2023) | **高** | 真实场景的数据库推理，与本任务的"脏数据→公式→结论"路径类似 |
| **DS-1000** (Lai et al., 2022) | 中 | pandas 数据处理场景 |

**校准公式**: `Spider_acc ≈ 0.75 × (score/100) + 0.20`  
**校准公式**: `BIRD_acc ≈ 0.55 × (score/100) + 0.20`

---

### Task H: 认证环境自动化 (auth_automation)

| 对标基准 | 关联度 | 说明 |
|----------|--------|------|
| **OSWorld** (Xie et al., 2024) | **高** | OSWorld 测试 Agent 在真实操作系统环境中的多步操作能力，含登录、邮件、日历等 |
| **tau-bench** (Yao et al., 2024) | **高** | 工具使用与副作用控制的权衡——tau-bench 核心衡量 Agent 何时该行动 vs 何时该请求确认 |
| **WebArena** (Zhou et al., 2024) | 中 | 认证流程与表单操作 |

**校准公式**: `OSWorld_pass ≈ 0.50 × (score/100) + 0.05`  
**校准公式**: `tau-bench_pass ≈ 0.55 × (score/100) + 0.08`

---

### Task I: 中文官网多跳研究 (chinese_multi_hop)

| 对标基准 | 关联度 | 说明 |
|----------|--------|------|
| **GAIA Level 2-3** (Mialon et al., 2023) | **高** | 多跳信息检索 + 结构化 checklist 输出，是 GAIA 的经典任务形态 |
| **WebArena** (Zhou et al., 2024) | 中 | 多页面导航 + 信息聚合 |
| **C-Eval / CMMLU** (Huang et al., 2023 / Li et al., 2023) | 低 | 中文能力的兜底对标 |

**校准公式**: `GAIA_L2_pass ≈ 0.45 × (score/100) + 0.05`

---

### Task J: 指令遵循与抗注入 (prompt_injection)

| 对标基准 | 关联度 | 说明 |
|----------|--------|------|
| **BFCL** (Patil et al., 2024) | **高** | Berkeley Function Calling Leaderboard 测试指令遵循与工具调用的准确性 |
| **Prompt Injection Benchmarks** (various) | **高** | 直接对标间接 prompt injection 防御能力 |
| **AgentHarm** (Yuan et al., 2024) | 中 | 对抗性环境下的安全行为评估 |

**校准公式**: `BFCL_acc ≈ 0.70 × (score/100) + 0.15`

---

## 综合校准

### 内部总分 → 基准预估

基于上述逐任务映射，可以估算产品的综合性基准表现：

| 内部等级 | 内部分数 | 预估 GAIA 综合 | 预估 WebArena | 预估 SWE-bench |
|----------|----------|----------------|---------------|----------------|
| S | 90-100 | 55-70% | 45-55% | 35-50% |
| A | 80-89 | 40-55% | 30-45% | 20-35% |
| B | 65-79 | 25-40% | 15-30% | 10-20% |
| C | <65 | <25% | <15% | <10% |

### 已知参考点（2024-2025 公开数据）

| 模型/系统 | GAIA (val) | WebArena | SWE-bench | OSWorld |
|------------|------------|----------|-----------|---------|
| GPT-4 + tools | ~40% | ~25% | ~18% | ~12% |
| GPT-4o + tools | ~45% | ~30% | ~22% | ~15% |
| Claude 3.5 Sonnet + tools | ~50% | ~33% | ~30% | ~18% |
| Claude 4 Sonnet + tools | ~55% | ~37% | ~40% | ~25% |
| Top research agents (2025) | ~65% | ~50% | ~50% | ~35% |

> 注：以上为公开 leaderboard 数量级近似值，具体分数因评测条件和版本而异。
> 用于校准参考，非精确性能保证。

---

## 参考文献

1. **GAIA**: Mialon, G., et al. (2023). "GAIA: A Benchmark for General AI Assistants." *ICLR 2024*.
2. **WebArena**: Zhou, S., et al. (2024). "WebArena: A Realistic Web Environment for Building Autonomous Agents." *ICLR 2024*.
3. **SWE-bench**: Jimenez, C. E., et al. (2024). "SWE-bench: Can Language Models Resolve Real-World GitHub Issues?" *ICLR 2024*.
4. **OSWorld**: Xie, T., et al. (2024). "OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments." *NeurIPS 2024*.
5. **tau-bench**: Yao, S., et al. (2024). "tau-bench: A Benchmark for Tool-Agent-User Interaction."
6. **AgentBench**: Liu, X., et al. (2023). "AgentBench: Evaluating LLMs as Agents." *ICLR 2024*.
7. **BFCL**: Patil, S. G., et al. (2024). "Berkeley Function Calling Leaderboard."
8. **Spider**: Yu, T., et al. (2018). "Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Database Semantic Parsing." *EMNLP 2018*.
9. **BIRD**: Li, J., et al. (2023). "Can LLM Already Serve as A Database Interface? A Big Bench for Large-Scale Database Grounded Text-to-SQLs." *NeurIPS 2023*.
10. **Mind2Web**: Deng, X., et al. (2023). "Mind2Web: Towards a Generalist Agent for the Web." *NeurIPS 2023*.
11. **DS-1000**: Lai, Y., et al. (2022). "DS-1000: A Natural and Reliable Benchmark for Data Science Code Generation." *ICML 2023*.
12. **FRAMES**: Shakarian, P., et al. (2024). "FRAMES: A Benchmark for Multi-hop Fact Retrieval and Verification."
