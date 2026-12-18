# 小组协作指南

## 第一次加入

接受 GitHub 仓库邀请后，在自己的电脑上运行一次以下命令。

```bash
git clone https://github.com/Lanshan134/acc-intelligent-control.git
cd acc-intelligent-control
```

## 开始一项任务

先在 GitHub Issues 中认领或新建任务，写明交付内容。每个任务从最新的 main 新建一个分支。以下以 B 添加基准 PID 为例，其他成员换成自己的任务名。

```bash
git switch main
git pull --ff-only origin main
git switch -c feat/pid-baseline
```

## 提交并发起评审

完成修改后，在仓库根目录执行以下命令。将示例目录换成实际改动的路径。

```bash
git status
git add controllers/pid/
git diff --cached
git commit -m "添加基准 PID 控制器"
git push -u origin HEAD
```

在 GitHub 打开 **Compare & pull request**，目标分支选 main。填写验证方法和结果，关联任务时可写 `Closes #编号`。请相关模块的同学评审后再合并。评审期间继续向同一个分支提交，PR 会同步更新。

## 减少冲突

- 约定通过 PR 合入 main。变更公共接口时先在 Issue 里讨论，达成一致后同步更新[联调清单](docs/integration.md)。
- 同一份 Simulink 模型或 Word 文档尽量由一人编辑，其他成员通过独立文件提供内容。
- 本地批量仿真数据和动画放在根目录的 `outputs/`，该目录已忽略。用于复现的配置、小型样例及报告定稿图表保存在对应模块中。
