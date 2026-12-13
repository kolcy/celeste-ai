"""最简单的驱动程序：让角色往右跑，再跳一下。

用法（游戏必须先启动并进入关卡）：
    cd D:\\celeste-ai\\python
    python drive.py
"""

from env import CelesteEnv, RIGHT, JUMP

RUN_FRAMES = 120      # 往右跑多少帧（60 帧 = 1 秒）

env = CelesteEnv()

obs = env.obs()
start_frame = obs["frame"]
print(f"起点: frame={start_frame} pos={obs['pos']}")

# ---- 往右跑 ----
for i in range(RUN_FRAMES):
    obs = env.step(RIGHT)
    if i % 30 == 0:
        print(f"  跑 {i:3d} 帧: x={obs['pos'][0]:.0f}  speed={obs['speed'][0]:.1f}")

# ---- 跳一下：只按两帧，制造一个"按下→松开"的边沿 ----
for _ in range(15):
    obs = env.step(RIGHT | JUMP)
print(f"起跳: y={obs['pos'][1]:.0f} onGround={obs['onGround']}")

# ---- 空中继续往右 ----
for _ in range(30):
    obs = env.step(RIGHT)

print(f"结束: frame={obs['frame']} pos={obs['pos']}")

# 这一行是关键：发送了多少次 step，游戏实际走了多少帧
elapsed = obs["frame"] - start_frame
print(f"\n发送 {RUN_FRAMES + 32} 次 step，游戏实际走了 {elapsed} 帧")
if elapsed > RUN_FRAMES + 32:
    print(f"多跑了 {elapsed - (RUN_FRAMES + 32)} 帧 —— 那是 Python 思考时空转的帧")

env.close()
