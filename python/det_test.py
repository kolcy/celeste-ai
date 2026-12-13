"""确定性测试：从同一个起点跑同一串固定动作，看结果是否完全一致。

测试协议（顺序很重要）：
  1. 进关卡，站着别动
  2. 暂停菜单 → 重试本关（让角色回到出生点）
  3. 运行本脚本
  4. 再重试一次本关，再运行一遍
  5. 重复三次

三次的 CHECKSUM 完全一致 → 确定性成立。
CHECKSUM 覆盖了整条轨迹的每一帧坐标，任何一帧不同都会导致校验和不同。
"""

import hashlib

from env import CelesteEnv, RIGHT, JUMP

# 固定动作序列：跑 60 帧 → 跳 15 帧 → 跑 60 帧
ACTIONS = [RIGHT] * 60 + [RIGHT | JUMP] * 15 + [RIGHT] * 60


def main():
    env = CelesteEnv()

    obs = env.obs()
    start_frame = obs["frame"]
    start_pos = tuple(obs["pos"])

    trace = []
    for action in ACTIONS:
        obs = env.step(action)
        trace.append(f"{obs['pos'][0]:.3f},{obs['pos'][1]:.3f}")

    end_frame = obs["frame"]
    end_pos = tuple(obs["pos"])
    end_state = obs["state"]

    digest = hashlib.md5("\n".join(trace).encode("utf-8")).hexdigest()[:12]

    print(f"START     frame={start_frame}  pos=({start_pos[0]:.3f}, {start_pos[1]:.3f})")
    print(f"END       frame={end_frame}  pos=({end_pos[0]:.3f}, {end_pos[1]:.3f})  state={end_state}")
    print(f"CHECKSUM  {digest}")
    print(f"轨迹点数  {len(trace)}")
    print()
    print("对比要点：END 的 frame 和 pos、以及 CHECKSUM，三次必须完全一样。")

    env.close()


if __name__ == "__main__":
    main()
