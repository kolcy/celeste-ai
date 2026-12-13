"""客观验证：游戏有没有真的被"锁帧"。

肉眼看不出"卡一点"和"卡死"的区别，所以用两个数字来判断：

  1) 空闲测试：连上后什么指令都不发，游戏帧号应该完全不动
  2) 速度测试：推进 60 帧（游戏时间 1 秒）需要多久现实时间

用法（游戏先启动并进入关卡）：
    cd D:\\celeste-ai\\python
    python test_freeze.py
"""

import time

from env import CelesteEnv, RIGHT

IDLE_SECONDS = 2.0

env = CelesteEnv()

obs0 = env.obs()
print(f"已连接。接下来 {IDLE_SECONDS} 秒不发任何指令，")
print("现在盯着游戏画面，它应该完全静止（不是变慢，是彻底不动）。")

time.sleep(IDLE_SECONDS)

obs1 = env.obs()
moved = obs1["frame"] - obs0["frame"]
print(f"\n空闲 {IDLE_SECONDS} 秒，游戏推进了 {moved} 帧")
if moved == 0:
    print("→ 冻结生效：游戏在等你")
elif moved < 30:
    print("→ 部分生效？帧数很少，可能是玩家在原地站着")
else:
    print("→ 没冻住：游戏仍在按真实时间跑")

# ---- 速度测试 ----
t0 = time.time()
for _ in range(60):
    env.step(RIGHT)
dt = time.time() - t0

print(f"\n推进 60 帧（游戏时间 1.0 秒）用了 {dt:.3f} 秒现实时间")
if dt < 0.5:
    print("→ 游戏时间由 Python 控制（远快于 1 秒 = 被锁帧）")
else:
    print("→ 游戏时间仍跟着墙上的钟走（每帧都在等 16.6ms）")

env.close()
