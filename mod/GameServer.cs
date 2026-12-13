using System;
using System.Globalization;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Text.Json;
using System.Threading;
using Celeste.Mod;

namespace CelesteAI
{
    /// <summary>
    /// 本地 TCP 服务端，实现 protocol.md。
    /// 只碰 <see cref="Session"/>，不直接触碰任何游戏对象。
    /// </summary>
    internal sealed class GameServer
    {
        private const int Port = 7878;
        private const int WaitTimeoutMs = 5000;

        private readonly Session _s;
        private TcpListener _listener;
        private Thread _thread;
        private volatile bool _running;

        public GameServer(Session session)
        {
            _s = session;
        }

        public void Start()
        {
            try
            {
                _listener = new TcpListener(IPAddress.Loopback, Port);
                _listener.Start();
                _running = true;
                _thread = new Thread(AcceptLoop) { IsBackground = true, Name = "CelesteAI-Server" };
                _thread.Start();
                Logger.Log(LogLevel.Info, "CelesteAI", "listening on 127.0.0.1:" + Port);
            }
            catch (Exception e)
            {
                Logger.Log(LogLevel.Error, "CelesteAI", "server start failed: " + e.Message);
            }
        }

        public void Stop()
        {
            _running = false;
            try { _listener?.Stop(); } catch { }

            lock (_s.Gate)
            {
                _s.Freeze = false;
                _s.HasPending = false;
                Monitor.PulseAll(_s.Gate);
            }
        }

        private void AcceptLoop()
        {
            while (_running)
            {
                TcpClient client;
                try
                {
                    client = _listener.AcceptTcpClient();
                }
                catch
                {
                    break;
                }

                client.NoDelay = true;
                Logger.Log(LogLevel.Info, "CelesteAI", "client connected");

                lock (_s.Gate)
                {
                    _s.Freeze = true;
                }

                try
                {
                    ServeClient(client);
                }
                catch (Exception e)
                {
                    Logger.Log(LogLevel.Warn, "CelesteAI", "client error: " + e.Message);
                }
                finally
                {
                    try { client.Close(); } catch { }

                    lock (_s.Gate)
                    {
                        _s.Freeze = false;
                        _s.HasPending = false;
                        Monitor.PulseAll(_s.Gate);
                    }

                    Logger.Log(LogLevel.Info, "CelesteAI", "client disconnected");
                }
            }
        }

        private void ServeClient(TcpClient client)
        {
            using (NetworkStream stream = client.GetStream())
            using (var reader = new StreamReader(stream, new UTF8Encoding(false)))
            using (var writer = new StreamWriter(stream, new UTF8Encoding(false)) { AutoFlush = true })
            {
                string line;
                while ((line = reader.ReadLine()) != null)
                {
                    writer.Write(Handle(line));
                    writer.Write('\n');
                }
            }
        }

        private string Handle(string line)
        {
            long id = 0;
            string cmd;
            int action = 0;
            int frames = 1;

            try
            {
                using (JsonDocument doc = JsonDocument.Parse(line))
                {
                    JsonElement root = doc.RootElement;

                    if (root.TryGetProperty("id", out JsonElement idEl))
                        id = idEl.GetInt64();

                    cmd = root.TryGetProperty("cmd", out JsonElement cmdEl)
                        ? (cmdEl.GetString() ?? "")
                        : "";

                    if (root.TryGetProperty("args", out JsonElement argsEl))
                    {
                        if (argsEl.TryGetProperty("action", out JsonElement aEl))
                            action = aEl.GetInt32();
                        if (argsEl.TryGetProperty("frames", out JsonElement nEl))
                            frames = nEl.GetInt32();
                    }
                }
            }
            catch (Exception e)
            {
                return Err(0, "bad json: " + e.Message);
            }

            switch (cmd)
            {
                case "ping":
                    return Ok(id, "{\"pong\":true}");

                case "obs":
                    return Ok(id, SnapshotJson());

                case "act":
                    return Ok(id, Act(action, frames));

                case "tick":
                    return Ok(id, Act(0, frames));

                case "reset":
                    return Ok(id, Reset());

                default:
                    return Err(id, "unknown cmd: " + cmd);
            }
        }

        /// <summary>执行 frames 帧同一个动作，等这些帧全部走完再返回。</summary>
        private string Act(int action, int frames)
        {
            if (frames < 1)
                frames = 1;

            lock (_s.Gate)
            {
                long target = _s.Frame + frames;

                _s.PendingAction = action;
                _s.PendingFrames = frames;
                _s.HasPending = true;
                Monitor.PulseAll(_s.Gate);

                WaitForFrameLocked(target, WaitTimeoutMs);
            }

            return SnapshotJson();
        }

        /// <summary>重开当前房间，等重建后的第一帧完成再返回。</summary>
        private string Reset()
        {
            lock (_s.Gate)
            {
                long target = _s.Frame + 1;

                _s.ResetRequested = true;
                _s.PendingAction = 0;
                _s.PendingFrames = 1;
                _s.HasPending = true;
                Monitor.PulseAll(_s.Gate);

                WaitForFrameLocked(target, WaitTimeoutMs * 2);
            }

            return SnapshotJson();
        }

        /// <summary>调用方必须已持有 Gate。</summary>
        private bool WaitForFrameLocked(long target, int timeoutMs)
        {
            DateTime deadline = DateTime.UtcNow.AddMilliseconds(timeoutMs);

            while (_s.Frame < target)
            {
                int remain = (int)(deadline - DateTime.UtcNow).TotalMilliseconds;
                if (remain <= 0)
                    return false;

                Monitor.Wait(_s.Gate, Math.Min(remain, 100));
            }

            return true;
        }

        private string SnapshotJson()
        {
            lock (_s.Gate)
            {
                return string.Format(
                    CultureInfo.InvariantCulture,
                    "{{\"frame\":{0},\"room\":\"{1}\",\"pos\":[{2},{3}],\"speed\":[{4},{5}]," +
                    "\"state\":{6},\"dashes\":{7},\"dead\":{8},\"onGround\":{9}}}",
                    _s.Frame,
                    Escape(_s.Room),
                    _s.X, _s.Y, _s.Vx, _s.Vy,
                    _s.State, _s.Dashes,
                    _s.Dead ? "true" : "false",
                    _s.OnGround ? "true" : "false");
            }
        }

        private static string Escape(string s)
        {
            return s.Replace("\\", "\\\\").Replace("\"", "\\\"");
        }

        private static string Ok(long id, string dataJson)
        {
            return "{\"id\":" + id.ToString(CultureInfo.InvariantCulture) +
                   ",\"ok\":true,\"data\":" + dataJson + "}";
        }

        private static string Err(long id, string message)
        {
            return "{\"id\":" + id.ToString(CultureInfo.InvariantCulture) +
                   ",\"ok\":false,\"error\":" + JsonSerializer.Serialize(message) + "}";
        }
    }
}
