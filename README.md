# Celeste AI

让程序从零学会玩《蔚蓝》，目标是把单机高难挑战（蔚蓝速通、空洞骑士五门）交给 AI。

不是录屏脚本，是真的逐帧控制：游戏时间由 Python 决定，没指令时游戏完全冻结。

## 当前进度

| 阶段 | 内容 | 状态 |
|---|---|---|
| M0 | Python 侧闭环（假服务端跑通） | ✅ |
| M1 | 读取游戏状态（坐标、速度、状态机） | ✅ |
| M2 | TCP 控制 + 逐帧输入注入 | ✅ |
| M3 | 时间控制（冻结/单步）+ 确定性验证 | ✅ |
| M4 | 自动重置房间（`reset`） | 待验证 |
| M5 | 搜索 / 强化学习 agent | 未开始 |

确定性验证结果：同一串 135 帧动作连跑三次，整条轨迹 MD5 完全一致。

## 架构

```
Python (env.py)
    │  一行一个 JSON，走 127.0.0.1:7878
    ▼
C# mod（游戏进程内）
    ├── Session.cs        线程间唯一共享状态
    ├── InputInjector.cs  伪造按键（挂 VirtualButton 节点）
    ├── GameServer.cs     TCP + 协议 + 冻结协调
    └── CelesteAIModule.cs 钩子 Player.Update，驱动单帧循环
```

核心机制：`Player.Update` 里如果没有待执行指令，就把游戏线程挂起。
渲染和物理一起停住，Python 想多慢就多慢；收到指令才走一帧。

## 目录

```
mod/                 C# mod（.NET 8，Everest 平台）
python/
  env.py             环境客户端
  drive.py           手写动作序列
  det_test.py        确定性测试
  jump_test.py       跳跃高度测量
  random_agent.py    随机策略基线
  bench.py           吞吐测试
  fake_server.py     不装游戏也能调试的假服务端
tools/
  members.ps1        反编译 Celeste.dll 查 API
protocol.md          通信协议
```

## 快速开始

前置：Windows、Steam 版 Celeste、Everest、.NET SDK。

```powershell
# 编译并自动部署到 Celeste/Mods/CelesteAI
cd mod
dotnet build -c Release
```

启动游戏进入关卡，然后：

```powershell
cd python
python -c "from env import CelesteEnv; e=CelesteEnv(); print(e.obs()); e.close()"
```

不装游戏也能调试协议：

```powershell
python fake_server.py     # 终端 1
python run_demo.py        # 终端 2
```

## 协议摘要

详见 [protocol.md](protocol.md)。

| 命令 | 说明 |
|---|---|
| `obs` | 读状态，不推进时间 |
| `act` | 执行动作 `frames` 帧，返回最后一帧状态 |
| `tick` | 空推 `frames` 帧 |
| `reset` | 重开当前房间 |
| `ping` | 健康检查 |

动作是 8 位掩码：左1 右2 上4 下8 跳16 冲32 抓64 确认128。

## 已知限制

- 只在单房间、无敌人场景验证过确定性
- `reset` 依赖 `Level.Reload()`，首次使用需验证稳定性
- 每次 `act` 有约 8ms 往返开销，批量帧可以摊薄
- 冻结期间游戏窗口不刷新，属预期行为

## 路线图

1. 验证 `reset` 稳定性
2. 实验框架：批量跑局、CSV 记录、曲线图
3. 第一个能稳定过房间的 agent（搜索起步）
4. 扩展到多房间 / boss

## 开发流程

`main` 受保护，禁止直接提交；改动走 `feat/` `fix/` `chore/` 分支，推送和合并由仓库所有者执行。

详见 [WORKFLOW.md](WORKFLOW.md)。
