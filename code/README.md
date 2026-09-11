# code/ —— 计算与复现目录

由 `math-templates` 技能铺设（S0 环境与资产准备）。本目录承载**所有产生论文级数字的代码**。

## 目录约定

```
code/
├─ src/              正式源码（每个脚本对应 run_record.csv 中的一条记录）
├─ outputs/          脚本输出（CSV / JSON / 日志），文件名与 run_id 关联
├─ tests/            真实数据 PoC（≤30 行，对应 poc_registry.csv）
├─ reproduce_all.py  一键复现入口
├─ run_official.py   正式测试入口（HTTPTransport → 官方模拟器）
└─ README.md
```

## 正式测试入口（run_official.py）

把问题 3/4 的三段式策略（扫频 → 交会 → 清除）原样接到真 HTTP 接口，**不改变算法与参数**：

```bash
python code/run_official.py --check                                # 探测接口是否已就绪（无副作用）
python code/run_official.py --problem q3 --dry-run                 # 只看计划，不发请求
python code/run_official.py --problem q3 --rehearsal --port 2027   # 本地彩排（起本地忠实模拟器 + 真 HTTP）
python code/run_official.py --problem q3 --robot-id "<参赛队号>"    # 演练 / 正式测试
```

- 输出：`code/outputs/OFFICIAL_<问题>_<时间戳>/`（`summary.json`、`指令序列.csv`、`填表卡片.txt`）
- `指令序列.csv` 即附件 1 要求的"程序自行记录指令序列与响应"（含 `request_id`、虚拟时间、墙钟）
- 彩排与 `q3_search.py`/`q4_search.py` 的冻结值一致（问题 3：t_v = 6879.9 s；问题 4：t_v = 12853.0 s）
- 操作步骤见仓库根目录 `测试怎么跑_图解版.md`

## 硬性规则

| 规则 | 说明 |
| --- | --- |
| 可复现 | 每个正式运行必须登记 `artifacts/registries/run_record.csv`，含命令、环境、种子、起止时间、输出路径 |
| 种子固定 | 随机种子从命令行或配置读取，**禁止**在脚本内写死 |
| 路径相对 | 一律使用相对工作区根目录的路径，禁止绝对路径（换机器即失效） |
| 匿名 | 代码注释、文件名、日志中**不得**出现学校、姓名、队号 |
| 无模板残留 | 不得残留旧竞赛的变量名、路径、场景标签、数值常量 |
| 输出登记 | 产出的每个论文级数字必须登记 `result_registry.csv` 并最终置为 `paper-ready` |

## 工作流

1. 在 `src/` 写脚本 → 2. 小规模真实数据 PoC 验证 schema（`tests/`，登记 `poc_registry.csv`）→ 3. 正式运行并登记 `run_record.csv` → 4. 结果写入 `result_registry.csv` → 5. 数值诊断写入 `numerical_diagnostics.csv`。

## 复现

```bash
python code/reproduce_all.py --dry-run   # 先看将要执行什么
python code/reproduce_all.py             # 正式重放全部 success 记录
```

> 触发门禁 `eg5`（正式代码运行即将开始）时，须先经 `math-hub` 确认。
