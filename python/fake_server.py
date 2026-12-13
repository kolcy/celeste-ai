"""假服务端：不装游戏也能把 Python 侧跑通。

它实现和真实 mod 完全一样的协议，内部是个极简平台跳跃玩具：
目标 x >= 60，30~35 是尖刺，跳过去就赢。

用法：
    python fake_server.py        # 另开一个终端
    python run_demo.py           # 跑随机策略
"""

import json
import socketserver
import sys

# Windows 控制台默认按本地编码输出，日志会变乱码。强制 UTF-8。
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

GOAL_X = 60.0
SPIKE_X0, SPIKE_X1 = 30.0, 35.0


class Toy:
    def __init__(self):
        self.reset()

    def reset(self):
        self.x = 0.0
        self.y = 0.0
        self.vy = 0.0
        self.on_ground = True
        self.dead = False
        self.frame = 0

    def snapshot(self):
        return {
            "frame": self.frame,
            "room": "toy",
            "pos": [self.x, self.y],
            "speed": [0.0, self.vy],
            "on_ground": self.on_ground,
            "dashes": 1,
            "stamina": 110,
            "dead": self.dead,
            "goal": self.x >= GOAL_X,
        }

    def step(self, action):
        if self.dead or self.x >= GOAL_X:
            return self.snapshot()

        left = bool(action & 1)
        right = bool(action & 2)
        jump = bool(action & 16)

        vx = (1.0 if right else 0.0) - (1.0 if left else 0.0)

        if jump and self.on_ground:
            self.vy = -4.0
            self.on_ground = False

        self.vy += 0.5
        self.y += self.vy
        if self.y >= 0:
            self.y = 0.0
            self.vy = 0.0
            self.on_ground = True

        self.x += vx

        if SPIKE_X0 <= self.x <= SPIKE_X1 and self.y > -3.0:
            self.dead = True

        self.frame += 1
        return self.snapshot()


TOY = Toy()
SAVES = {}


class Handler(socketserver.StreamRequestHandler):
    def handle(self):
        for raw in self.rfile:
            try:
                req = json.loads(raw)
            except json.JSONDecodeError:
                self._send({"id": None, "ok": False, "error": "bad json"})
                continue

            req_id = req.get("id")
            cmd = req.get("cmd")
            args = req.get("args") or {}

            try:
                if cmd == "obs":
                    data = TOY.snapshot()
                elif cmd == "act":
                    data = TOY.step(int(args.get("action", 0)))
                elif cmd == "tick":
                    data = TOY.snapshot()
                    for _ in range(int(args.get("n", 1))):
                        data = TOY.step(0)
                elif cmd == "save":
                    SAVES[int(args.get("slot", 0))] = dict(
                        x=TOY.x, y=TOY.y, vy=TOY.vy,
                        on_ground=TOY.on_ground, dead=TOY.dead, frame=TOY.frame,
                    )
                    data = {"saved": True}
                elif cmd == "load":
                    s = SAVES.get(int(args.get("slot", 0)))
                    if s is None:
                        raise ValueError("empty slot")
                    TOY.x, TOY.y, TOY.vy = s["x"], s["y"], s["vy"]
                    TOY.on_ground, TOY.dead, TOY.frame = s["on_ground"], s["dead"], s["frame"]
                    data = TOY.snapshot()
                elif cmd == "reset":
                    TOY.reset()
                    data = TOY.snapshot()
                elif cmd == "ping":
                    data = {"pong": True}
                else:
                    raise ValueError(f"unknown cmd: {cmd}")

                self._send({"id": req_id, "ok": True, "data": data})
            except Exception as exc:
                self._send({"id": req_id, "ok": False, "error": str(exc)})

    def _send(self, obj):
        self.wfile.write((json.dumps(obj) + "\n").encode("utf-8"))
        self.wfile.flush()


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    with Server(("127.0.0.1", 7878), Handler) as srv:
        print("fake server: 127.0.0.1:7878  (Ctrl+C 退出)")
        srv.serve_forever()
