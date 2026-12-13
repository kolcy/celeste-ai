"""批量跑局、记录数据、生成曲线。

这是所有实验的入口，也是视频的数据来源。

用法（游戏先启动并进入关卡）：
    python experiment.py --episodes 20
    python experiment.py --episodes 50 --policy stuck_jumper
    python experiment.py --episodes 20 --goal-x 300

产物：
    runs/<时间戳>/episodes.csv    每局一行
    runs/<时间戳>/progress.png    曲线图
"""

import argparse
import csv
import datetime
import pathlib
import random
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from env import CelesteEnv
from policies import build_policy

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

# Windows 上让中文正常显示
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def run_episode(env, policy, rng, max_frames, goal_x):
    """跑一局，返回这一局的统计。"""
    policy.reset()
    obs = env.reset()

    start_room = obs["room"]
    start_x = obs["pos"][0]
    peak = start_x
    frames = 0
    success = False
    reason = "timeout"

    while frames < max_frames:
        action, hold = policy.act(obs, rng)
        obs = env.step(action, hold)
        frames += hold

        if obs["pos"][0] > peak:
            peak = obs["pos"][0]

        if obs["room"] != start_room:
            success = True
            reason = "room_change"
            break

        if goal_x is not None and peak >= goal_x:
            success = True
            reason = "goal_x"
            break

        if obs["dead"]:
            reason = "death"
            break

    return {
        "start_x": start_x,
        "peak_x": peak,
        "gained": peak - start_x,
        "frames": frames,
        "success": success,
        "reason": reason,
    }


def plot_progress(rows, policy_name, path):
    episodes = [r["episode"] for r in rows]
    peaks = [r["peak_x"] for r in rows]

    best = []
    running = float("-inf")
    for p in peaks:
        running = max(running, p)
        best.append(running)

    fig, ax = plt.subplots(figsize=(10, 5), dpi=120)
    ax.scatter(episodes, peaks, s=14, alpha=0.55, label="每局最远距离")
    ax.plot(episodes, best, linewidth=2.2, label="历史最好")
    ax.set_xlabel("第几局")
    ax.set_ylabel("最远 x 坐标")
    ax.set_title(f"策略 {policy_name} 的进步曲线")
    ax.grid(alpha=0.25)
    ax.legend()
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--episodes", type=int, default=20)
    ap.add_argument("--max-frames", type=int, default=600, help="单局上限，60 帧 = 1 秒")
    ap.add_argument("--policy", default="random")
    ap.add_argument("--goal-x", type=float, default=None, help="x 超过它算通关")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--no-plot", action="store_true")
    ap.add_argument("--out-dir", default="runs", help="结果输出根目录")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    policy = build_policy(args.policy)

    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = pathlib.Path(args.out_dir) / f"{stamp}_{args.policy}"
    out_dir.mkdir(parents=True, exist_ok=True)

    env = CelesteEnv()

    rows = []
    best = float("-inf")
    started = time.time()

    print(f"策略={policy.name}  局数={args.episodes}  单局上限={args.max_frames} 帧")
    print(f"输出目录: {out_dir}")
    print()

    try:
        for episode in range(1, args.episodes + 1):
            result = run_episode(env, policy, rng, args.max_frames, args.goal_x)
            result["episode"] = episode
            rows.append(result)
            best = max(best, result["peak_x"])

            flag = "✅" if result["success"] else "  "
            print(f"{flag} #{episode:3d}  frames={result['frames']:4d}  "
                  f"peak={result['peak_x']:8.1f}  best={best:8.1f}  "
                  f"({result['reason']})")
    except KeyboardInterrupt:
        print("\n手动中断，保存已有数据")
    finally:
        env.close()

    if not rows:
        print("没有跑到任何一局，退出")
        return

    csv_path = out_dir / "episodes.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["episode", "start_x", "peak_x", "gained",
                                               "frames", "success", "reason"])
        writer.writeheader()
        writer.writerows(rows)

    success_count = sum(1 for r in rows if r["success"])
    elapsed = time.time() - started

    print()
    print(f"共 {len(rows)} 局，成功 {success_count} 局")
    print(f"最远 {best:.1f}  耗时 {elapsed:.1f}s  平均每局 {elapsed / len(rows):.1f}s")
    print(f"明细: {csv_path}")

    if not args.no_plot:
        png_path = out_dir / "progress.png"
        plot_progress(rows, policy.name, png_path)
        print(f"曲线: {png_path}")


if __name__ == "__main__":
    main()
