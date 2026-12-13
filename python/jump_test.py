"""测跳跃高度：按住跳跃键不同帧数，能跳多高？

用来把「感觉跳得矮」变成具体数字。

用法（站在一块平地、头顶没天花板的地方）：
    python jump_test.py
"""

from env import CelesteEnv, JUMP

HOLDS = [3, 6, 9, 12, 15, 20]


def jump_once(env, hold):
    """跳一次，返回（起跳前 y, 最高点 y, 高度）。"""
    # 先等落地
    for _ in range(120):
        obs = env.obs()
        if obs["onGround"]:
            break
        obs = env.step(0)

    y0 = obs["pos"][1]

    # 按住跳跃 hold 帧
    for _ in range(hold):
        obs = env.step(JUMP)

    # 松开，等落地
    top = obs["pos"][1]
    for _ in range(120):
        obs = env.step(0)
        if obs["pos"][1] < top:
            top = obs["pos"][1]
        if obs["onGround"] and obs["pos"][1] >= y0 - 1:
            break

    return y0, top, y0 - top


def main():
    env = CelesteEnv()

    obs = env.obs()
    print(f"起点 pos={obs['pos']}  onGround={obs['onGround']}")
    print()

    for hold in HOLDS:
        y0, top, height = jump_once(env, hold)
        print(f"按住 {hold:2d} 帧  →  最高 {height:5.1f} 像素")

    print()
    print("蔚蓝一格 8 像素。对照这个数，你就知道能跳过几格。")

    env.close()


if __name__ == "__main__":
    main()
