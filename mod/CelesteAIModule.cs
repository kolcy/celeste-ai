using System;
using System.Threading;
using Celeste;
using Celeste.Mod;

namespace CelesteAI
{
    /// <summary>
    /// mod 入口。职责只有三件：
    /// 1. 装配 Session / InputInjector / GameServer
    /// 2. 挂 Player.Update 的钩子，做「等待指令 → 执行指令 → 记录快照」的循环
    /// 3. 处理重开房间
    /// </summary>
    public class CelesteAIModule : EverestModule
    {
        public static CelesteAIModule Instance;

        private readonly Session _session = new Session();
        private readonly InputInjector _injector = new InputInjector();
        private GameServer _server;
        private bool _frozenLastFrame;

        public CelesteAIModule()
        {
            Instance = this;
        }

        public override void Load()
        {
            On.Celeste.Player.Update += Player_Update;
            _server = new GameServer(_session);
            _server.Start();
            Logger.Log(LogLevel.Info, "CelesteAI", "module loaded");
        }

        public override void Unload()
        {
            On.Celeste.Player.Update -= Player_Update;
            _server?.Stop();
            _injector.Detach();
        }

        private void Player_Update(On.Celeste.Player.orig_Update orig, Player self)
        {
            _injector.AttachIfNeeded();

            Session session = _session;

            if (session.Freeze)
            {
                WaitForCommand(session);

                if (session.ResetRequested)
                {
                    session.ResetRequested = false;
                    ReloadRoom(self);
                    return; // 场景已重建，self 已经失效，不能再往下走
                }

                int action;
                lock (session.Gate)
                {
                    action = session.PendingAction;
                    if (--session.PendingFrames <= 0)
                        session.HasPending = false;
                }

                _injector.Apply(action);
                _frozenLastFrame = true;
            }
            else if (_frozenLastFrame)
            {
                // 客户端断开：松开所有虚拟按键，把控制权还给键盘
                _injector.Release();
                _frozenLastFrame = false;
            }

            orig(self);

            Level level = self.Scene as Level;

            lock (session.Gate)
            {
                session.Frame++;
                session.X = self.Position.X;
                session.Y = self.Position.Y;
                session.Vx = self.Speed.X;
                session.Vy = self.Speed.Y;
                session.State = self.StateMachine.State;
                session.Dashes = self.Dashes;
                session.Dead = self.Dead;
                session.OnGround = self.OnSafeGround;
                session.Room = level?.Session?.Level ?? "";
                Monitor.PulseAll(session.Gate);
            }
        }

        /// <summary>
        /// 没有指令时把游戏线程挂起，让「游戏时间」完全由 Python 决定。
        /// 5 秒收不到指令就自动恢复自由运行，避免客户端异常退出后游戏永久卡死。
        /// </summary>
        private static void WaitForCommand(Session session)
        {
            lock (session.Gate)
            {
                while (session.Freeze && !session.HasPending && !session.ResetRequested)
                {
                    if (!Monitor.Wait(session.Gate, 5000))
                    {
                        Logger.Log(LogLevel.Warn, "CelesteAI", "no command for 5s, resuming free run");
                        session.Freeze = false;
                        Monitor.PulseAll(session.Gate);
                        break;
                    }
                }
            }
        }

        private void ReloadRoom(Player self)
        {
            try
            {
                Level level = self.Scene as Level;
                level?.Reload();
            }
            catch (Exception e)
            {
                Logger.Log(LogLevel.Error, "CelesteAI", "reload failed: " + e.Message);

                lock (_session.Gate)
                {
                    _session.HasPending = false;
                    _session.ResetRequested = false;
                }
            }
        }
    }
}
