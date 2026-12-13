using System;

namespace CelesteAI
{
    /// <summary>
    /// 游戏线程与网络线程之间唯一共享的数据。
    /// 所有字段只能在 <see cref="Gate"/> 锁内读写。
    /// </summary>
    internal sealed class Session
    {
        public readonly object Gate = new object();

        // ---- 快照：游戏线程写，网络线程读 ----
        public long Frame;
        public float X, Y, Vx, Vy;
        public int State, Dashes;
        public bool Dead, OnGround;
        public string Room = "";

        // ---- 控制：网络线程写，游戏线程读 ----
        public bool Freeze;          // 客户端连着时为 true，没客户端时完全不接管游戏
        public bool HasPending;
        public int PendingAction;
        public int PendingFrames;    // 这条指令还要连续执行几帧
        public bool ResetRequested;
    }

    /// <summary>动作位掩码，与 protocol.md 保持一致。</summary>
    internal static class ActionBits
    {
        public const int Left = 1;
        public const int Right = 2;
        public const int Up = 4;
        public const int Down = 8;
        public const int Jump = 16;
        public const int Dash = 32;
        public const int Grab = 64;
        public const int Confirm = 128;
    }
}
