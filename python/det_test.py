"""确定性测试：自动重开房间，跑同一串动作 N 次，比较整条轨迹。

不需要手动重试了——reset 已经能用。

用法：
    python det_test.py
    python det_test.py --trials 5
"""

import argparse
import hashlib
import sys

from env import CelesteEnv, RIGHT, JUMP

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# 固定动作序列：跑 60 帧 → 跳 15 帧 → 跑 60 帧
ACTIONS = [RIGHT] * 60 + [RIGHT | JUMP] * 15 + [RIGHT] * 60


def run_trial(env, actions):
    obs = env.reset()
    start_pos = tuple(obs["pos"])

    trace = []
    for action in actions:
        obs = env.step(action)
        trace.append(f"{obs['pos'][0]:.3f},{obs['pos'][1]:.3f}")

    digest = hashlib.md5("\n".join(trace).encode("utf-8")).hexdigest()[:12]
    return start_pos, tuple(obs["pos"]), obs["frame"], digest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trials", type=int, default=3)
    args = ap.parse_args()

    env = CelesteEnv()
    results = [run_trial(env, ACTIONS) for _ in range(args.trials)]
    env.close()

    for i, (start, end, frame, digest) in enumerate(results, 1):
        print(f"#{i}  起点=({start[0]:.3f}, {start[1]:.3f})  "
              f"终点=({end[0]:.3f}, {end[1]:.3f})  frame={frame}  checksum={digest}")

    checksums = {r[3] for r in results}
    starts = {r[0] for r in results}

    print()
    if len(starts) > 1:
        print("❌ 起点就不一致：reset 没有回到同一个状态")
    elif len(checksums) == 1:
        print(f"✅ {args.trials} 次轨迹完全一致，确定性成立")
    else:
        print("❌ 起点一致但轨迹分叉：游戏中存在未被固定的随机源")


if __name__ == "__main__":
    main()
