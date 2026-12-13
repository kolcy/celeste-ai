"""最小闭环 demo：随机策略 + 尝试次数统计 + 日志落盘。

先跑 fake_server.py，再跑这个。
接真实游戏时只改 --port（或什么都不改，如果 mod 也监听 7878）。
"""

import argparse
import csv
import random
import sys
import time

# Windows 控制台默认按本地编码输出，日志会变乱码。强制 UTF-8。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from env import CelesteEnv, LEFT, RIGHT, JUMP


def run(env: CelesteEnv, max_frames: int, seed: int, max_attempts: int = 0):
    random.seed(seed)
    attempts = 0
    best_x = float("-inf")
    rows = []

    while max_attempts <= 0 or attempts < max_attempts:
        attempts += 1
        obs = env.reset()

        for _ in range(max_frames):
            # 随机策略：往右为主，偶尔跳、偶尔往左
            action = RIGHT
            if random.random() < 0.06:
                action = JUMP | RIGHT
            elif random.random() < 0.03:
                action = LEFT

            obs = env.step(action)
            best_x = max(best_x, obs["pos"][0])

            if obs["dead"]:
                break
            if obs.get("goal"):
                rows.append({"attempt": attempts, "frames": obs["frame"],
                             "success": 1, "best_x": best_x})
                print(f"[成功] 第 {attempts} 次尝试，用了 {obs['frame']} 帧")
                return attempts, rows

        rows.append({"attempt": attempts, "frames": obs["frame"],
                     "success": 0, "best_x": best_x})
        if attempts % 50 == 0:
            print(f"  第 {attempts} 次尝试，最远 x={best_x:.1f}，帧={obs['frame']}")

    return attempts, rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=7878)
    ap.add_argument("--frames", type=int, default=600, help="每次尝试最多帧数")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--max-attempts", type=int, default=0, help="0 = 不限，直到成功")
    ap.add_argument("--csv", default="attempts.csv")
    args = ap.parse_args()

    with CelesteEnv(args.host, args.port) as env:
        if not env.ping():
            raise SystemExit("连不上服务端：确认 fake_server.py 或游戏 mod 在跑")

        t0 = time.time()
        attempts, rows = run(env, args.frames, args.seed, args.max_attempts)
        dt = time.time() - t0

        with open(args.csv, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["attempt", "frames", "success", "best_x"])
            w.writeheader()
            w.writerows(rows)

        print(f"\n总计 {attempts} 次尝试，耗时 {dt:.1f}s，约 {attempts / dt:.1f} 次/秒")
        print(f"明细已写入 {args.csv}")


if __name__ == "__main__":
    main()
