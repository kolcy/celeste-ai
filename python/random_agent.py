"""随机 agent：乱按 10 秒，看能往前推进多少。

每局开始前手动「重试本关」，然后运行本脚本。
脚本连接时会冻结游戏，跑完断开后自动解冻，你就能去重试了。

用法：
    python random_agent.py
    python random_agent.py --frames 1200 --seed 7
"""

import argparse
import random

from env import CelesteEnv, LEFT, RIGHT, JUMP, DASH, GRAB


def sample_action(rng, stuck):
    """偏向往右；卡住的时候更想跳。"""
    a = 0

    if rng.random() < 0.88 or stuck:
        a |= RIGHT
    elif rng.random() < 0.35:
        a |= LEFT

    jump_chance = 0.25 if stuck else 0.06
    if rng.random() < jump_chance:
        a |= JUMP

    if rng.random() < 0.012:
        a |= DASH
    if rng.random() < 0.012:
        a |= GRAB

    return a


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", type=int, default=600, help="总帧数（60 帧 = 1 秒）")
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    rng = random.Random(args.seed)
    env = CelesteEnv()

    obs = env.obs()
    start_x = obs["pos"][0]
    best_x = start_x
    best_frame = 0
    deaths = 0
    was_dead = False
    frames = 0

    print(f"起点 x={start_x:.0f}  frame={obs['frame']}")

    while frames < args.frames:
        # 90 帧（1.5 秒）没进步，就认为卡住了
        stuck = (frames - best_frame) > 90

        action = sample_action(rng, stuck)

        # 跳跃要按住一段时间才有高度，其他动作短按
        if action & JUMP:
            hold = rng.randint(10, 16)
        else:
            hold = rng.randint(1, 6)

        for _ in range(hold):
            if frames >= args.frames:
                break
            obs = env.step(action)
            frames += 1

            if obs["pos"][0] > best_x + 0.5:
                best_x = obs["pos"][0]
                best_frame = frames

            if obs["dead"] and not was_dead:
                deaths += 1
            was_dead = obs["dead"]

        if frames // 60 != (frames - hold) // 60:
            flag = "  ← 卡住" if stuck else ""
            print(f"  {frames:4d} 帧  x={obs['pos'][0]:7.0f}  最远={best_x:7.0f}  死亡={deaths}{flag}")

    gained = best_x - start_x
    print()
    print(f"结束  frame={obs['frame']}  用了 {frames} 帧")
    print(f"最远推进 {gained:.0f} 像素  死亡 {deaths} 次")
    print()
    print("记下这个数字。下次重试本关再跑，看能不能超过它。")

    env.close()


if __name__ == "__main__":
    main()
