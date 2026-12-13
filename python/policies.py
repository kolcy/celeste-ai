"""策略集合。

每个策略要实现两个方法：
    reset()                每局开始时调用，清空内部状态
    act(obs, rng)          返回 (动作, 持续帧数)

换算法只需要新增一个类，实验框架不用改。
"""

from env import LEFT, RIGHT, JUMP, DASH, GRAB


class RandomPolicy:
    """随机乱按：偏向往右，偶尔跳、冲、抓。用来当基线。"""

    name = "random"

    def __init__(self, jump_chance=0.06, hold_range=(1, 6), jump_hold=(10, 16)):
        self.jump_chance = jump_chance
        self.hold_range = hold_range
        self.jump_hold = jump_hold

    def reset(self):
        pass

    def act(self, obs, rng):
        action = 0

        roll = rng.random()
        if roll < 0.88:
            action |= RIGHT
        elif roll < 0.93:
            action |= LEFT

        if rng.random() < self.jump_chance:
            action |= JUMP
        if rng.random() < 0.012:
            action |= DASH
        if rng.random() < 0.012:
            action |= GRAB

        if action & JUMP:
            frames = rng.randint(*self.jump_hold)
        else:
            frames = rng.randint(*self.hold_range)

        return action, frames


class RightPolicy:
    """一直往右跑，从不跳。最朴素的对照基线。"""

    name = "right"

    def reset(self):
        pass

    def act(self, obs, rng):
        return RIGHT, 1


class StuckJumper:
    """一直往右，卡住就跳。

    一个不学习的启发式策略，但能说明「会跳」值多少分。
    """

    name = "stuck_jumper"

    def __init__(self, stall_frames=30, jump_hold=14):
        self.stall_frames = stall_frames
        self.jump_hold = jump_hold
        self._best_x = None
        self._still = 0
        self._jumping = 0

    def reset(self):
        self._best_x = None
        self._still = 0
        self._jumping = 0

    def act(self, obs, rng):
        x = obs["pos"][0]

        if self._best_x is None or x > self._best_x + 0.5:
            self._best_x = x
            self._still = 0
        else:
            self._still += 1

        if self._jumping > 0:
            self._jumping -= 1
            return RIGHT | JUMP, 1

        if self._still >= self.stall_frames:
            self._still = 0
            self._jumping = self.jump_hold
            return RIGHT | JUMP, 1

        return RIGHT, 1


POLICIES = {
    RandomPolicy.name: RandomPolicy,
    RightPolicy.name: RightPolicy,
    StuckJumper.name: StuckJumper,
}


def build_policy(name):
    if name not in POLICIES:
        raise SystemExit(f"未知策略 {name}，可选：{', '.join(POLICIES)}")
    return POLICIES[name]()
