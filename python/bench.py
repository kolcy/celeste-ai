"""吞吐测试：一次走多帧到底能快多少。

用法（游戏先启动并进入关卡）：
    python bench.py
"""

import sys
import time

from env import CelesteEnv, RIGHT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

CALLS = 200


def bench(env, frames_per_call):
    t0 = time.perf_counter()
    for _ in range(CALLS):
        env.step(RIGHT, frames=frames_per_call)
    elapsed = time.perf_counter() - t0

    total_frames = CALLS * frames_per_call
    per_call = elapsed / CALLS * 1000
    fps = total_frames / elapsed

    print(f"一次 {frames_per_call:2d} 帧  每次 {per_call:6.2f} ms   {fps:8.1f} 帧/秒")


def main():
    env = CelesteEnv()

    obs = env.obs()
    print(f"起点 pos={obs['pos']}  frame={obs['frame']}")
    print()

    for n in (1, 2, 4, 8):
        bench(env, n)

    print()
    print("帧/秒 越高，跑实验越快。一次多帧用在对精度要求不高的场合。")

    env.close()


if __name__ == "__main__":
    main()
