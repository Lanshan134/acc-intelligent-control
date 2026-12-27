# 基于多种智能控制算法的汽车自适应巡航系统仿真与性能比较

在相同的车辆模型和交通工况下，以常规 PID 为基准，比较模糊自适应 PID、PSO-PID 和 BP-PID 的跟车表现。

## 项目分工

| 成员 | 工作目录 | 交付内容 |
| --- | --- | --- |
| A | [simulation](simulation/) | 车辆模型、交通工况、统一仿真平台与动画 |
| B | [controllers/pid](controllers/pid/) 和 [controllers/fuzzy_pid](controllers/fuzzy_pid/) | 基准 PID、模糊自适应 PID 及对比实验 |
| C | [controllers/pso_pid](controllers/pso_pid/) | 粒子群优化、PID 参数整定及控制实验 |
| D | [controllers/bp_pid](controllers/bp_pid/) | BP 神经网络控制器及实验 |
| E | [analysis](analysis/) 和 [report](report/) | 评价指标、统计分析、绘图与报告整合 |

## 运行基础仿真

在仓库根目录使用 Python 3.10 或更高版本运行，基础模型仅依赖标准库。

```bash
python -m simulation
python -m unittest discover -s tests -v
```

第一条命令使用[示例 PD 控制器](simulation/__main__.py)运行 60 s 匀速跟车，输出 `outputs/s1_demo.csv`。两车初速均为 20 m/s，初始净车距 45 m，初始期望车距 35 m。第二条命令运行模型与仿真循环测试。

可以直接调用车辆模型，或将实现了 `reset()` 和 `compute(obs)` 的控制器传给统一仿真循环。

```python
from simulation import Vehicle, simulate
from simulation.__main__ import ExamplePD

car = Vehicle(velocity=20.0)
car.step(control=2.0, dt=0.1)  # 就地更新车辆状态

result = simulate(ExamplePD(), [20.0] * 601, initial_distance=45.0)
print(result.status, result.reason, result.rows[-1]["distance"])
```

`simulate` 接收等间隔前车速度样本（m/s），默认间隔 0.1 s。可传入 `vehicle=car` 指定自车初始状态，仿真使用其副本。结果状态为 `completed`、`collision` 或 `controller_error`。调用 `result.to_csv(path)` 可导出状态序列，失败原因见 `result.reason`。

## 可直接使用的数据集

拉取仓库后，从各目录的 `manifest.csv` 读取场景信息，按清单所在目录解析 `trajectory` 相对路径。每条轨迹包含 `time`（s）和 `lead_velocity`（m/s）。重新生成的本地副本写入 `outputs/`。

| 数据 | 场景或轨迹数 | 清单 |
| --- | ---: | --- |
| 自建固定矩阵 | 34 个场景 | [fixed](datasets/synthetic/fixed/manifest.csv) |
| 自建随机开发集，种子 42 | 20 个场景 | [dev_42_20](datasets/synthetic/dev_42_20/manifest.csv) |
| OpenACC，Casale 与 Vicolungo | 105 段轨迹 | [openacc](datasets/openacc/manifest.csv) |

OpenACC 轨迹取自 Hang Zhou、Ke Ma、Shixiao Liang、Xiaopeng Li、Xiaobo Qu 发布的 [Ultra-AV v4（CC0）](https://doi.org/10.6084/m9.figshare.26339512.v4)。本项目按轨迹提取前车速度并将时间归零。[源文件与校验值](datasets/openacc/sources.csv)

## 自建数据集

在仓库根目录执行 `python -m simulation.datasets --count 20 --seed 42`，生成固定矩阵和随机开发集。参数只影响开发集。输出目录分别为 `outputs/synthetic/fixed/` 和 `outputs/synthetic/dev_42_20/`，再次运行会更新对应的同名文件。

每个目录的 `manifest.csv` 记录场景编号、用途、初始条件、变速参数、评价时间窗和轨迹文件名。轨迹 CSV 只有 `time,lead_velocity` 两列，单位为 s 和 m/s。S1 各场景共用一份匀速轨迹，运行时要使用各自的自车初速和净车距。

也可以直接在内存中运行。各算法使用同一批开发场景，固定参数后再做测试。

```python
from simulation.datasets import development_set, test_matrix
from simulation.__main__ import ExamplePD

controller = ExamplePD()
for case in development_set(count=20, seed=42):
    result = case.run(controller)
    print(case.scenario_id, result.status, result.rows[-1]["error"])

independent_tests = [case for case in test_matrix() if case.role == "test"]
```

固定矩阵包含 34 个场景，其中 32 个用于独立比较。参数和筛选口径见[规范第 3.1 节](docs/experiment-design.md)。

## OpenACC 真实前车轨迹

使用 [Ultra-AV 整理版](https://doi.org/10.6084/m9.figshare.26339512) 的 [step3_Casale.csv](https://api.figshare.com/v2/file/download/59770070) 和 [step3_Vicolungo.csv](https://api.figshare.com/v2/file/download/59770088)。将这两个文件按上述名称放入 `outputs/openacc_raw/`，在仓库根目录运行 `python -m simulation.datasets.openacc`。脚本核对文件 SHA-256 后生成 `outputs/openacc/`。

- `sources.csv` 记录源文件名、下载地址和校验值。数据背景见 [OpenACC 原论文](https://publications.jrc.ec.europa.eu/repository/handle/JRC124153) 和 [Ultra-AV 论文](https://www.nature.com/articles/s41597-024-03795-y)。
- `manifest.csv` 按地点与原始轨迹编号索引，记录原始起始时间、车辆编号、时长、速度范围及相邻速度差分极值（m/s²）。`duplicate_of` 检查完全相同的前车速度序列，轨迹编号本身不能证明独立试验。
- 每段 CSV 保留原始 `Speed_LV`，时间从零开始，采样间隔 0.1 s。列名为 `time,lead_velocity`，单位为 s 和 m/s。时长及最低车速标记仅供筛选，全部 105 段均保留，未分配实验用途。

## 首次联调

先阅读[实验设计与仿真平台技术规范](docs/experiment-design.md)。B、C、D 可从第 2 节的控制器接口开始，E 从第 5 节的日志与评价指标开始。

[A 组仿真平台开发计划](docs/platform-plan.md)列出了各阶段交付物、接入时间和验收条件。

1. A 和 E 牵头，在 [联调清单](docs/integration.md) 中记录小组确认的接口和数据格式。
2. A 和 B 先用常规 PID 跑通一个工况，E 用输出数据验证指标计算。
3. B、C、D 接入各自的控制器，使用同一套测试工况。E 汇总四种方法的结果。

开发步骤见 [协作指南](CONTRIBUTING.md)。
