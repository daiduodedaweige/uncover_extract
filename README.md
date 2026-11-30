# uncover-extract

读取 Synopsys VDB，把每个实例没覆盖到的点列出来。支持 Line（语句）、Toggle（信号翻转）、Branch（分支）、Condition（条件）四类覆盖。需要查某个点为什么没覆盖时，再交给 Codex 分析。

一般只需要两步：**从 VDB 生成报告 → 从报告里挑一个 UC 编号，让 Codex 分析。**

下面的终端命令都在仓库根目录执行。示例中的 VDB、源码目录和输出路径，请换成自己的路径。

## 运行前需要什么

| 要做的事 | 需要的环境 |
| --- | --- |
| 从 VDB 生成报告、查询原始覆盖信息或 KDB | Python 3.10+、Verdi Python NPI、可用许可证；已验证版本为 U-2023.03 |
| 用已有结果重新生成报告、导出数据、检查报告 | Python 3.10+，不需要 Verdi 或许可证 |
| 让 Codex 分析单个点 | 本仓库的 `uncover_analyse/`；查设计逻辑时需要匹配的 KDB，或显式选择 `pyslang>=11,<12` 并提供完整编译配置 |
| 运行文末的仿真测试 | VCS、Verdi 和可用许可证 |

## 常用命令

```bash
make extract                  # 提取覆盖率
make clean                    # 清理全部输出，等同于 bash clean.sh
bash clean.sh --dry-run        # 预览清理范围和相关任务
```

`make extract` 默认读取 `merged0608.vdb` 和 `rtl/`，合并全部测试，提取 `line tgl branch cond` 四类覆盖，输出到 `out/extrace_result/coverage-instances/`。需要 Python 3.10+、Verdi NPI 和可用许可证。

可以按需覆盖 Make 变量：

```bash
make extract VDB=/path/to/model.vdb RTL_ROOT=/path/to/rtl
make extract OUT=out/extrace_result/run2 METRICS="line tgl"
make extract TEST_ARGS="--tests mode0 mode1"
make extract EXTRA_ARGS="--overwrite"
```

`PYTHON` 默认是 `python3`；`TEST_ARGS` 默认是 `--all-tests`；`EXTRA_ARGS` 可传入其他提取参数。已有非空结果目录需要换一个 `OUT`，或显式使用 `--overwrite`。

项目输出统一组织为：

```text
out/
├── analyse_result/       # 单点分析：result_analyse_UC-000123/ 等
└── extrace_result/       # 覆盖提取、重新分页、导出与检查结果
    └── coverage-instances/
```

`bash clean.sh` 和 `make clean` 会先终止使用本项目 `out/` 的工具任务及其子进程，再删除整个 `out/`，包括单点分析、历史记录、覆盖提取结果和隐藏残留。`out/` 不存在时正常退出。显式指定在 `out/` 外的输出不在清理范围内。

直接运行提取脚本时，默认输出位置取当前工作目录所属的 Git 根；没有 Git 根时取当前工作目录。显式 `--out` 仍按传入路径输出。单点分析的项目根定位规则见第 2 节。

## 1. 从 VDB 生成未覆盖报告

```bash
python3 uncover_extract.py \
  --vdb merged0608.vdb \
  --rtl-root rtl \
  --metrics line tgl branch cond \
  --all-tests \
  --out out/extrace_result/coverage-instances
```

- **作用：** 读取 VDB 中所有测试的合并覆盖结果，按实例列出未覆盖点。每个实例只统计自己，子实例单独列出。
- **输入：** `merged0608.vdb` 是覆盖库目录；`rtl` 是本地 RTL 源码目录。
- **输出：** `out/extrace_result/coverage-instances/`，先打开其中的 `report.md`。

`--all-tests` 表示合并全部测试。只想看指定测试时，换成 `--tests mode0 mode1`。两者不能同时使用。VDB 只有一个测试时可以都不写；有多个测试时必须选一种。

输出目录里的主要文件：

| 文件或目录 | 用来做什么 |
| --- | --- |
| `report.md` | 总入口：看各实例的未覆盖数量，点链接进入明细 |
| `reports/instances/` | 未覆盖点明细：UC 编号、源码位置、信号或分支等信息 |
| `coverage_facts.sqlite` | 保存覆盖数据，供后续查询、分析和重新生成报告使用 |
| `instance_summary.json` | 供程序读取的实例统计、分页和编号范围 |
| `analysis_manifest.json` | 记录用了哪份 VDB、哪些测试和哪些参数 |
| `execution.log` | 提取日志，出错时查看 |

工具在 VDB 副本上读取数据，原 VDB 保持不变。找不到源码时仍会保存覆盖数据，但后续源码定位和原因分析可能受限。

### 只看某个实例

```bash
python3 uncover_extract.py \
  --vdb merged0608.vdb \
  --rtl-root rtl \
  --metrics line tgl branch cond \
  --all-tests \
  --instance-root tb_top.u_DongJiangTop.hnx.slice \
  --out out/extrace_result/slice
```

- **作用：** 只提取 `tb_top.u_DongJiangTop.hnx.slice` 及其所有子实例。
- **输入：** 同上，另加实例的完整层级路径。
- **输出：** `out/extrace_result/slice/`，文件结构同上。

### 提取命令的常用参数

| 参数 | 作用 |
| --- | --- |
| `--vdb DIR` | 必填，输入 VDB 目录 |
| `--out DIR` | 输出结果目录；省略时为项目根目录下的 `out/extrace_result/coverage-instances/` |
| `--rtl-root DIR` | 本地源码目录；多个目录就重复写这个参数 |
| `--metrics line tgl branch cond` | 选择覆盖类型；省略时自动探测。也接受 `toggle`、`condition` |
| `--all-tests` | 合并 VDB 中全部测试 |
| `--tests NAME ...` | 只合并列出的测试，不能和 `--all-tests` 同用 |
| `--instance-root PATH` | 只看指定实例及其子实例；可以重复写 |
| `--path-map OLD NEW` | 把编译记录中的源码路径前缀映射到本地目录；可以重复写 |
| `--exclude-file FILE` | 读取已有覆盖排除文件，排除的点不列入报告；可以重复写 |
| `--verdi-home DIR` | 指定 Verdi 安装目录；默认取 `VERDI_HOME`，未设置时取 `/nfs/tools/synopsys/verdi/U-2023.03` |
| `--work-dir DIR` | 存放 VDB 副本和临时文件，默认用系统临时目录 |
| `--timeout SECONDS` | 提取超时，默认 3600 秒 |
| `--batch-size N` | 每批读取多少条覆盖数据，默认 256，范围 1–500 |
| `--overwrite` | 替换已有的本工具结果目录；会清空报告中的人工勾选，失败时保留替换前的结果 |
| `--validate-urg --urg-bin /path/to/urg` | 额外用 URG 核对全设计覆盖总数，结果写入输出目录的 `urg_validation/`；不能和 `--instance-root` 同用 |

再次提取时，建议换一个新的 `--out` 目录。

## 2. 让 Codex 分析一个未覆盖点

先打开 `report.md`，进入明细页，复制要分析的编号，例如 `UC-000123`。然后把下面这段话发给 Codex，**不是在终端执行**：

```text
请使用当前仓库的 uncover_analyse/SKILL.md，
分析 out/extrace_result/coverage-instances 中的未覆盖项 UC-000123。
```

- **作用：** 查这个点要满足什么条件才能覆盖、目前有什么线索、下一步该检查或补什么激励。
- **输入：** 结果目录和完整 UC 编号。分析设计逻辑时，还可提供与本次覆盖对应的 `simv.daidir`（KDB）、RTL 源码和验证环境源码路径。
- **输出：** 项目根目录下的 `out/analyse_result/result_analyse_UC-000123/`，主要看 `analysis.md`。

```text
out/analyse_result/result_analyse_UC-000123/
├── analysis.md       # 阅读这个：覆盖条件、发现、原因判断和下一步
├── analysis.json     # 同一份分析的结构化数据
├── evidence.jsonl   # 查询证据和失败记录
├── manifest.json    # 分析对象、运行状态和文件清单
├── logs/            # 按需保存的查询日志
└── runs/            # 重复分析时保留的历史记录
```

结果目录和 skill 已在对话中明确后，可以直接说“继续分析 UC-000124”。**不用先导出 JSONL。**

输出位置优先取覆盖结果所在的 Git 仓库根；结果在仓库外时，取当前工作目录所在的 Git 仓库根；都没有时取当前工作目录。所有单点分析统一放在该项目的 `out/analyse_result/` 下。同一项目中，不同结果里的相同 UC 编号会使用同名分析目录，遇到目标冲突时脚本会停止并提示。

分析会区分“原因已确认”“已定位缺失条件”“候选原因”和“无法可靠分析”。源码或 KDB 与覆盖库对不上、证据不够时，报告会写明。合并覆盖数据没有每次运行的完整时序，部分原因仍需波形或重跑仿真确认。

### 编号和勾选框是什么意思

```markdown
- [ ] 编号：UC-000001；源码文件：foo.sv；行号：38
- [x] 编号：UC-000002；源码文件：foo.sv；行号：42；信号 / 覆盖点 / 方向：data[0] / 0 -> 1
```

- `UC-000001` 是这份结果中一个未覆盖点的编号。交给 Codex 时照抄完整编号，包括大写字母和前面的零。
- `[ ]` 和 `[x]` 供你手动记录“待分析 / 已分析”。勾选不代表已经覆盖，Codex 分析后也不会自动勾选。
- 换了 VDB、测试集合或覆盖范围后，同一编号可能指向别的点；同一份数据只调整分页，编号不变。
- 统计中的 `0` 表示没有常规未覆盖点；`—` 表示没选、没采到或没有可分析点，具体原因看报告。特殊覆盖状态另列，不能只凭 `0` 判断全部覆盖。

明细默认每页最多 2000 个点、约 1 MiB，点多时会分页，所有未覆盖点都会保留。

## 3. 调整报告每页条数

```bash
python3 -m uncover_extract.rebuild_report \
  --result out/extrace_result/coverage-instances \
  --out out/extrace_result/custom-pages \
  --page-size 1000 \
  --page-bytes 1048576
```

- **作用：** 用已保存的覆盖数据重新生成报告，每页最多 1000 个点、约 1 MiB。
- **输入：** `--result` 指向已有结果目录，其中需要有 `coverage_facts.sqlite` 和 `analysis_manifest.json`。
- **输出：** `out/extrace_result/custom-pages/`，包含复制的覆盖数据库、重新分页的报告、实例统计和结果说明。

`--page-size` 控制每页点数，`--page-bytes` 控制每页大小上限，单位是字节。重新分页后，UC 编号保持不变。

这一步不读取 VDB，不重跑仿真，不需要许可证。`--out` 必须是不存在的新目录，且不能与来源目录相互包含。生成的报告全部未勾选，来源目录和已有分析结果保持不变。

## 4. 导出数据给其他程序用（可选）

```bash
python3 -m uncover_extract.export_facts \
  --result out/extrace_result/coverage-instances \
  --out out/extrace_result/all-holes.jsonl.gz
```

- **作用：** 把全部未覆盖点导出成文本，方便自己写程序统计或处理。
- **输入：** `--result` 指向已有结果目录，读取其中的 `coverage_facts.sqlite`。
- **输出：** `out/extrace_result/all-holes.jsonl.gz`，gzip 压缩的 JSONL 文件，每行一个覆盖点。

每条包含实例、覆盖类型、源码位置、覆盖状态和定位信息。整数 `point_no` 对应报告中的 UC 编号，例如 `123` 对应 `UC-000123`。输出文件必须不存在；不需要压缩就把文件名改成 `out/extrace_result/all-holes.jsonl`。

## 5. 检查报告有没有漏点或编号错误

```bash
python3 scripts/check_instances.py \
  --result out/extrace_result/coverage-instances \
  --out out/extrace_result/report-check.json
```

- **作用：** 把报告与覆盖数据库逐条核对，检查数量、顺序、遗漏、重复、编号、分页和链接。
- **输入：** `--result` 指向要检查的结果目录。
- **输出：** 终端检查结果和 `out/extrace_result/report-check.json`。成功时含 `"passed": true`，失败时命令报错退出。

`--out` 可省略，省略时只在终端显示；指定的输出文件必须不存在。加 `--reference 另一份结果目录`，还会比较两份结果中各实例的原始覆盖状态。

## 6. 开发测试（修改代码时使用）

### 不调用 VCS / Verdi 的测试

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s uncover_analyse/tests -v
```

- **作用：** 第一条检查覆盖提取工具，第二条检查单点分析脚本。
- **输入：** 仓库中的代码和测试用例。
- **输出：** 终端里的逐项结果，全部通过时显示 `OK`。

`PYTHONDONTWRITEBYTECODE=1` 只是让 Python 不生成 `.pyc` 缓存文件。

### 生成一个小 VDB，测试实际读取流程

以下命令按顺序执行，需要 VCS、Verdi 和许可证。所有输出目录都选尚不存在的路径。

```bash
python3 scripts/build_fixture.py --out /tmp/coverage-fixture

python3 uncover_extract.py \
  --vdb /tmp/coverage-fixture/model.vdb \
  --all-tests \
  --rtl-root examples/fixture \
  --out /tmp/coverage-fixture-result

python3 uncover_analyse/tests/check_native.py \
  --result /tmp/coverage-fixture-result

python3 scripts/run_scenarios.py \
  --vdb /tmp/coverage-fixture/model.vdb \
  --out validation/instance-scenarios

python3 scripts/check_missing_identity.py \
  --vdb /tmp/coverage-fixture/model.vdb \
  --out validation/instance-no-identity
```

| 命令 | 作用 | 输入 | 输出 |
| --- | --- | --- | --- |
| `build_fixture.py` | 编译示例 RTL，跑 `mode0`、`mode1` 两个测试 | `examples/fixture/fixture.sv` | `/tmp/coverage-fixture/model.vdb`、仿真程序和日志 |
| `uncover_extract.py` | 从示例 VDB 生成报告 | 上一步的 VDB 和示例 RTL | `/tmp/coverage-fixture-result/` |
| `check_native.py` | 检查四类覆盖点的原生查询、测试合并及 pyslang 设计连接；还需安装 `pyslang>=11,<12` | 上一步的结果，仅适用于这个示例 | 终端结果，以及 `out/analyse_result/` 中所选 UC 点的查询记录和日志 |
| `run_scenarios.py` | 检查测试合并、实例筛选、分页、导出等流程，并用 URG 核对 | 示例 VDB；需要可用的 URG | `validation/instance-scenarios/` 下的各场景结果、日志和 `scenario_results.json` |
| `check_missing_identity.py` | 检查缺少 XML 辅助定位信息时，未覆盖数据是否仍一致 | 示例 VDB，默认使用 `mode0` | `validation/instance-no-identity/` 下的两组结果、日志和 `identity_results.json` |

## 更多说明

- [单点分析流程](uncover_analyse/SKILL.md)
- [四类覆盖点的具体含义](uncover_analyse/references/metrics.md)
- [KDB / pyslang 配置及查询命令](uncover_analyse/references/design-backends.md)
- [分析结果文件格式](uncover_analyse/references/output-schema.md)
