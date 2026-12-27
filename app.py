import asyncio
import threading
import time
from flask import Flask, jsonify, render_template_string, request
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent, ConnectEvent, GiftEvent

app = Flask(__name__)

# Cấu hình mặc định
state = {
    "seconds": 3600,  # Mặc định 60 phút (3600 giây)
    "running": False,
    "last_action": "Chưa kết nối...",
    "connected": False,
    "tiktok_user": "",
}

# Quy định cộng/trừ giây theo tên quà (có thể sửa tùy ý)
# Tên quà lấy theo tên tiếng Anh mặc định của TikTok
GIFT_RULES = {
    "Rose": 60,        # Hoa hồng: +1 phút
    "TikTok": 120,     # Logo TikTok: +2 phút
    "GG": -60,         # GG: -1 phút
    "Finger Heart": 300, # Bắn tim: +5 phút
}

client = None
tiktok_thread = None

def timer_loop():
  while True:
    if state["running"] and state["seconds"] > 0:
      state["seconds"] -= 1
    time.sleep(1)

threading.Thread(target=timer_loop, daemon=True).start()

def run_tiktok_client(username):
  global client
  loop = asyncio.new_event_loop()
  asyncio.set_event_loop(loop)

  client = TikTokLiveClient(unique_id=f"@{username.replace('@', '')}")

  @client.on(ConnectEvent)
  async def on_connect(event: ConnectEvent):
    state["connected"] = True
    state["last_action"] = f"Đã kết nối live @{username}!"

  @client.on(GiftEvent)
  async def on_gift(event: GiftEvent):
    gift_name = event.gift.name
    repeat = event.gift.count if event.gift.streakable else 1
    sender = event.user.nickname

    if gift_name in GIFT_RULES:
      delta = GIFT_RULES[gift_name] * repeat
      state["seconds"] = max(0, state["seconds"] + delta)
      sign = "+" if delta > 0 else ""
      state["last_action"] = f"{sender} tặng {repeat}x {gift_name} ({sign}{delta}s)"
    else:
      # Quà khác không có trong danh sách thì mặc định cộng 30s
      delta = 30 * repeat
      state["seconds"] += delta
      state["last_action"] = f"{sender} tặng {repeat}x {gift_name} (+{delta}s)"

  @client.on(CommentEvent)
  async def on_comment(event: CommentEvent):
    text = event.comment.strip().lower()
    if text == "+1":
      state["seconds"] += 10
      state["last_action"] = f"{event.user.nickname} comment +1 (+10s)"
    elif text == "-1":
      state["seconds"] = max(0, state["seconds"] - 10)
      state["last_action"] = f"{event.user.nickname} comment -1 (-10s)"

  try:
    client.run()
  except Exception as e:
    state["connected"] = False
    state["last_action"] = f"Lỗi kết nối: {str(e)}"

# Giao diện Web (Dark Mode)
HTML_PAGE = """
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TN Gaming - Live Timer</title>
    <style>
        body {
            background-color: #0d0d0f;
            color: #ffffff;
            font-family: 'Segoe UI', Tahoma, sans-serif;
            text-align: center;
            margin: 0;
            padding: 20px;
        }
        .card {
            background: #1a1a20;
            border-radius: 16px;
            padding: 20px;
            max-width: 400px;
            margin: 0 auto;
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
        }
        #timer {
            font-size: 52px;
            font-weight: bold;
            color: #00f2fe;
            letter-spacing: 2px;
            margin: 15px 0;
            text-shadow: 0 0 15px rgba(0, 242, 254, 0.4);
        }
        .status {
            font-size: 13px;
            color: #aaa;
            min-height: 20px;
            margin-bottom: 15px;
        }
        .online { color: #00ff88; }
        input {
            width: 70%;
            padding: 10px;
            border-radius: 8px;
            border: 1px solid #333;
            background: #111;
            color: #fff;
            font-size: 14px;
        }
        button {
            padding: 10px 14px;
            border: none;
            border-radius: 8px;
            font-weight: bold;
            cursor: pointer;
            margin: 4px;
            font-size: 14px;
        }
        .btn-connect { background: #fe2c55; color: #fff; }
        .btn-start { background: #00c853; color: #fff; }
        .btn-pause { background: #ffab00; color: #000; }
        .btn-add { background: #2979ff; color: #fff; }
        .btn-sub { background: #d50000; color: #fff; }
        .row { margin-top: 12px; }
    </style>
</head>
<body>
    <div class="card">
        <h3>⏱ ĐẾM GIỜ TIKTOK LIVE</h3>
        <div>
            <input type="text" id="username" placeholder="Nhập ID (vd: idollatao)" value="idollatao">
            <button class="btn-connect" onclick="connectLive()">Kết nối</button>
        </div>

        <div id="timer">01:00:00</div>
        <div class="status" id="status">Chưa kết nối...</div>

        <div class="row">
            <button class="btn-start" onclick="action('start')">▶ Bắt đầu</button>
            <button class="btn-pause" onclick="action('pause')">⏸ Tạm dừng</button>
        </div>
        <div class="row">
            <button class="btn-add" onclick="adjust(60)">+1 phút</button>
            <button class="btn-add" onclick="adjust(300)">+5 phút</button>
            <button class="btn-sub" onclick="adjust(-60)">-1 phút</button>
            <button class="btn-sub" onclick="adjust(-300)">-5 phút</button>
        </div>
    </div>

    <script>
        function formatTime(sec) {
            let h = Math.floor(sec / 3600);
            let m = Math.floor((sec % 3600) / 60);
            let s = sec % 60;
            return [h, m, s].map(v => v < 10 ? "0" + v : v).join(":");
        }

        async function updateState() {
            try {
                let res = await fetch('/state');
                let data = await res.json();
                document.getElementById('timer').innerText = formatTime(data.seconds);
                let st = document.getElementById('status');
                st.innerText = data.last_action;
                st.className = data.connected ? 'status online' : 'status';
            } catch(e) {}
        }

        async function connectLive() {
            let u = document.getElementById('username').value.trim();
            if (!u) return alert("Nhập ID TikTok!");
            await fetch('/connect?user=' + encodeURIComponent(u));
            updateState();
        }

        async function action(act) {
            await fetch('/control?act=' + act);
            updateState();
        }

        async function adjust(sec) {
            await fetch('/control?add=' + sec);
            updateState();
        }

        setInterval(updateState, 1000);
        updateState();
    </script>
</body>
</html>
"""

@app.route("/")
def index():
  return render_template_string(HTML_PAGE)

@app.route("/state")
def get_state():
  return jsonify(state)

@app.route("/connect")
def connect():
  global tiktok_thread
  user = request.args.get("user", "").strip()
  if not user:
    return jsonify({"ok": False})
  state["tiktok_user"] = user
  state["last_action"] = f"Đang kết nối tới @{user}..."
  tiktok_thread = threading.Thread(
      target=run_tiktok_client, args=(user,), daemon=True
  )
  tiktok_thread.start()
  return jsonify({"ok": True})

@app.route("/control")
def control():
  act = request.args.get("act")
  add = request.args.get("add")
  if act == "start":
    state["running"] = True
  elif act == "pause":
    state["running"] = False
  elif add:
    state["seconds"] = max(0, state["seconds"] + int(add))
  return jsonify({"ok": True})

if __name__ == "__main__":
  app.run(host="0.0.0.0", port=5000)
