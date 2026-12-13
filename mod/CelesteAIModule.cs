using System;
using System.Threading;
using Celeste;
using Celeste.Mod;

namespace CelesteAI
{
    /// <summary>
    /// mod 入口。
    ///
    /// 钩子挂在 Level.Update 上而不是 Player.Update：
    /// 1. Level.Update 每帧都会跑，角色死亡/重生期间也跑，帧计数不会断
    /// 2. 重开房间（Reload）会替换所有实体，如果在实体遍历途中调用会抛
    ///    "Collection was modified"，而 Level.Update 开头是安全的调用点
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
            On.Celeste.Level.Update += Level_Update;
            _server = new GameServer(_session);
            _server.Start();
            Logger.Log(LogLevel.Info, "CelesteAI", "module loaded");
        }

        public override void Unload()
        {
            On.Celeste.Level.Update -= Level_Update;
            _server?.Stop();
            _injector.Detach();
        }

        private void Level_Update(On.Celeste.Level.orig_Update orig, Level self)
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
                    ArmOneFrame(session);
                    return; // 这一帧的实体已经被替换，不再跑原逻辑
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
                // 客户端断开：松开虚拟按键，把控制权还给键盘
                _injector.Release();
                _frozenLastFrame = false;
            }

            orig(self);

            PublishSnapshot(self);
        }

        private void PublishSnapshot(Level level)
        {
            Player player = level.Tracker.GetEntity<Player>();
            Session session = _session;

            lock (session.Gate)
            {
                session.Frame++;

                if (player != null)
                {
                    session.X = player.Position.X;
                    session.Y = player.Position.Y;
                    session.Vx = player.Speed.X;
                    session.Vy = player.Speed.Y;
                    session.State = player.StateMachine.State;
                    session.Dashes = player.Dashes;
                    session.Dead = player.Dead;
                    session.OnGround = player.OnSafeGround;
                }
                else
                {
                    session.Dead = true;
                    session.OnGround = false;
                    session.State = -1;
                }

                session.Room = level.Session?.Level ?? "";
                Monitor.PulseAll(session.Gate);
            }
        }

        /// <summary>
        /// 没有指令时挂起游戏线程，让游戏时间完全由客户端决定。
        /// 5 秒收不到指令自动恢复自由运行，避免客户端异常退出后游戏永久卡死。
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

        private void ReloadRoom(Level level)
        {
            try
            {
                level.Reload();
                Logger.Log(LogLevel.Info, "CelesteAI", "room reloaded");
            }
            catch (Exception e)
            {
                Logger.Log(LogLevel.Error, "CelesteAI", "reload failed: " + e.Message);
            }
        }

        /// <summary>重开之后补一帧待执行指令，让客户端能等到帧号继续推进。</summary>
        private static void ArmOneFrame(Session session)
        {
            lock (session.Gate)
            {
                session.PendingAction = 0;
                session.PendingFrames = 1;
                session.HasPending = true;
                Monitor.PulseAll(session.Gate);
            }
        }
    }
}
