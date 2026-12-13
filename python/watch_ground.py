import time
from env import CelesteEnv

env = CelesteEnv()
last = None

try:
    while True:
        obs = env.obs()
        now = obs["onGround"]
        if now != last:
            print(f"frame={obs['frame']}  onGround={now}")
        last = now
        time.sleep(0.1)
except KeyboardInterrupt:
    print("\n停止")
finally:
    env.close()