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

## 首次联调

1. A 和 E 牵头，在 [联调清单](docs/integration.md) 中记录小组确认的接口和数据格式。
2. A 和 B 先用常规 PID 跑通一个工况，E 用输出数据验证指标计算。
3. B、C、D 接入各自的控制器，使用同一套测试工况。E 汇总四种方法的结果。

仓库目前只包含协作框架。开发步骤见 [协作指南](CONTRIBUTING.md)。
