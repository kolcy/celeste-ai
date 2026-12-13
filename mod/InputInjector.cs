using System;
using Celeste.Mod;
using Monocle;

namespace CelesteAI
{
    /// <summary>
    /// 把动作位掩码写进游戏输入。
    ///
    /// 轴（MoveX/MoveY）直接写 Value 字段；
    /// 按钮（跳/冲/抓）靠往 VirtualButton.Nodes 里挂自己的节点，
    /// 由节点替我们回答 Check/Pressed/Released。
    /// </summary>
    internal sealed class InputInjector
    {
        private sealed class VirtualNode : VirtualButton.Node
        {
            public bool Held;
            public bool Prev;

            public override bool Check => Held;
            public override bool Pressed => Held && !Prev;
            public override bool Released => !Held && Prev;
        }

        private readonly VirtualNode _jump = new VirtualNode();
        private readonly VirtualNode _dash = new VirtualNode();
        private readonly VirtualNode _grab = new VirtualNode();
        private volatile bool _attached;

        public bool Attached => _attached;

        /// <summary>
        /// 必须在游戏输入系统初始化之后再调用，否则 Nodes 还是 null。
        /// 所以由 Player_Update 首次触发，而不是 Load()。
        /// </summary>
        public void AttachIfNeeded()
        {
            if (_attached)
                return;

            try
            {
                Celeste.Input.Jump.Nodes.Add(_jump);
                Celeste.Input.Dash.Nodes.Add(_dash);
                Celeste.Input.Grab.Nodes.Add(_grab);
                _attached = true;
                Logger.Log(LogLevel.Info, "CelesteAI", "input nodes attached");
            }
            catch (Exception e)
            {
                Logger.Log(LogLevel.Error, "CelesteAI", "attach input nodes failed: " + e.Message);
            }
        }

        public void Detach()
        {
            if (!_attached)
                return;

            try
            {
                Celeste.Input.Jump.Nodes.Remove(_jump);
                Celeste.Input.Dash.Nodes.Remove(_dash);
                Celeste.Input.Grab.Nodes.Remove(_grab);
            }
            catch
            {
                // 卸载阶段游戏可能已经在拆场景了，忽略
            }

            _attached = false;
        }

        /// <summary>执行一帧动作。必须在 orig(self) 之前调用。</summary>
        public void Apply(int action)
        {
            _jump.Prev = _jump.Held;
            _dash.Prev = _dash.Held;
            _grab.Prev = _grab.Held;

            _jump.Held = (action & ActionBits.Jump) != 0;
            _dash.Held = (action & ActionBits.Dash) != 0;
            _grab.Held = (action & ActionBits.Grab) != 0;

            Celeste.Input.MoveX.Value = Axis(action & ActionBits.Right, action & ActionBits.Left);
            Celeste.Input.MoveY.Value = Axis(action & ActionBits.Down, action & ActionBits.Up);
        }

        /// <summary>松开所有键，并把轴归零。</summary>
        public void Release()
        {
            Apply(0);
        }

        private static int Axis(int positive, int negative)
        {
            return (positive != 0 ? 1 : 0) - (negative != 0 ? 1 : 0);
        }
    }
}
