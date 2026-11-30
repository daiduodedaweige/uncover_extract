<p align="center">
  <picture>
    <source media="(max-width: 640px)" srcset="assets/hero-mobile.svg">
    <img src="assets/hero.svg" width="1280" alt="uncover-extract：看清每一个未覆盖点，按实例定位、按编号分析、用证据说明">
  </picture>
</p>

<p align="center">
  <strong>Synopsys VDB 覆盖提取与单点分析工具</strong>
</p>

<p align="center">
  <a href="#快速开始">快速开始</a> ·
  <a href="../README.md">使用说明</a> ·
  <a href="../uncover_analyse/SKILL.md">分析 skill</a> ·
  <a href="https://github.com/daiduodedaweige/uncover_extract/issues">问题反馈</a>
</p>

## 能做什么

- **找到未覆盖点**：按实例列出 Line、Toggle、Branch、Condition 四类未覆盖点，附源码位置和 UC 编号。
- **分析覆盖条件**：把报告目录和 UC 编号交给 Codex，查看覆盖条件、原因判断和下一步建议。
- **保留可复查的数据**：生成 Markdown 报告和 SQLite 数据库，支持离线调整分页、导出 JSONL，以及用 URG 核对总数。

## 从输入到输出

<p align="center">
  <picture>
    <source media="(max-width: 640px)" srcset="assets/workflow-mobile.svg">
    <img src="assets/workflow.svg" width="1280" alt="工作流程：输入 VDB 和 RTL，生成逐实例未覆盖报告，再由 Codex 分析指定 UC 编号，输出分析报告">
  </picture>
</p>

## 快速开始

读取 VDB 需要 **Python 3.10+、Verdi Python NPI 和可用许可证**。以下命令在仓库根目录执行，VDB 和 RTL 路径换成自己的。

### 1. 生成未覆盖报告

```bash
python3 uncover_extract.py \
  --vdb simv.vdb \
  --rtl-root rtl \
  --metrics line tgl branch cond \
  --all-tests \
  --out out/extrace_result/coverage-instances
```

**输入：** `simv.vdb` 覆盖库和 `rtl/` 源码目录。<br>
**输出：** `out/extrace_result/coverage-instances/`，先打开 `report.md`，再进入实例明细。

`--all-tests` 合并全部测试；只看指定测试时，换成 `--tests 测试名`。

### 2. 分析一个未覆盖点

从明细里复制编号，把下面这段话发给 Codex：

```text
请使用当前仓库的 uncover_analyse/SKILL.md。
结果目录：out/extrace_result/coverage-instances
分析未覆盖项：UC-000123。
```

**输入：** 报告目录和完整 UC 编号；分析设计逻辑时，提供匹配的 KDB 或完整设计编译配置。<br>
**输出：** 项目根目录下的 `out/analyse_result/result_analyse_UC-000123/analysis.md`，包含覆盖条件、关键证据、原因判断和下一步。证据不足的地方会明确说明。

---

已有结果的分页、导出和报告检查只需 Python。更多参数与操作见 [使用说明](../README.md)，设计资料的配置见 [分析后端说明](../uncover_analyse/references/design-backends.md)。
