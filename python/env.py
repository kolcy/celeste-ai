"""Celeste AI —— Python 侧环境客户端。

对端是游戏里的 C# mod（游戏端），也可以对着 fake_server.py 假服务端调试。
两者协议一致，所以代码不用改就能切换。
"""

import json
import socket


class CelesteEnv:
    """一行一个 JSON 的 TCP 客户端，封装成 reset/step/obs 的用法。"""

    def __init__(self, host="127.0.0.1", port=7878, timeout=15.0):
        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self._f = self.sock.makefile("rwb")
        self._seq = 0

    # ---------- 底层 ----------

    def _call(self, cmd, **args):
        self._seq += 1
        request = {"id": self._seq, "cmd": cmd, "args": args}
        self._f.write((json.dumps(request) + "\n").encode("utf-8"))
        self._f.flush()

        line = self._f.readline()
        if not line:
            raise ConnectionError("对端断开连接（游戏关了？mod 崩了？）")

        response = json.loads(line)
        if response.get("id") != self._seq:
            raise RuntimeError(f"响应 id 不匹配：期望 {self._seq}，收到 {response.get('id')}")
        if not response.get("ok"):
            raise RuntimeError(f"命令 {cmd} 失败：{response.get('error')}")
        return response["data"]

    # ---------- 协议 ----------

    def obs(self):
        """读取当前状态，不推进时间。"""
        return self._call("obs")

    def step(self, action, frames=1):
        """执行同一个动作 frames 帧，返回最后一帧的观测。

        frames > 1 可以减少网络往返，适合随机策略、数据采集这些不要求逐帧决策的场合。
        真正的逐帧控制请用 frames=1。
        """
        return self._call("act", action=int(action), frames=int(frames))

    def tick(self, frames=1):
        """不按键，空推 frames 帧。"""
        return self._call("tick", frames=int(frames))

    def reset(self):
        """重开当前房间，返回出生点状态。"""
        return self._call("reset")

    def ping(self):
        try:
            return bool(self._call("ping").get("pong"))
        except Exception:
            return False

    def close(self):
        try:
            self._f.close()
            self.sock.close()
        except Exception:
            pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


# 动作位掩码（见 protocol.md）
LEFT, RIGHT, UP, DOWN = 1, 2, 4, 8
JUMP, DASH, GRAB, CONFIRM = 16, 32, 64, 128
