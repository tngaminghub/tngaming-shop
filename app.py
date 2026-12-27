import asyncio
import json
import os
import threading
import time
from flask import Flask, jsonify, render_template_string, request
from TikTokLive import TikTokLiveClient
from TikTokLive.events import CommentEvent, ConnectEvent, GiftEvent

app = Flask(__name__)
lock = threading.Lock()
STATE_FILE = "state.json"
SECONDS_PER_COIN = 3600

GIFT_RULES = {
    "ice cream": {"name": "Kem ốc quế", "label": "-1 Giờ", "delta": -3600},
    "gift bag": {"name": "Túi quà", "label": "-20 Giờ", "delta": -20 * 3600},
    "bear": {"name": "Gấu ôm tim", "label": "-200 Giờ", "delta": -200 * 3600},
    "rose": {"name": "Hoa hồng", "label": "+1 Giờ", "delta": 3600},
    "finger heart": {"name": "Bắn tim tay", "label": "+5 Giờ", "delta": 5 * 3600},
    "red rose": {"name": "Hoa hồng đỏ", "label": "+10 Giờ", "delta": 10 * 3600},
    "donut": {"name": "Donut", "label": "+30 Giờ", "delta": 30 * 3600},
    "hands heart": {"name": "Tay ôm tim", "label": "+200 Giờ", "delta": 200 * 3600},
}

default_state = {
    "seconds": 3600,
    "total_added": 0,
    "total_sub": 0,
    "running": False,
    "last_tick": time.time(),
    "connected": False,
    "tiktok_user": "",
    "last_action": "Chưa kết nối...",
    "last_gift": None,
}

def load_state():
  if os.path.exists(STATE_FILE):
    try:
      with open(STATE_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        merged = {**default_state, **data}
        merged["last_tick"] = time.time()
        return merged
    except Exception:
      pass
  return dict(default_state)

state = load_state()

def save_state_locked():
  try:
    with open(STATE_FILE, "w", encoding="utf-8") as f:
      json.dump(state, f, ensure_ascii=False)
  except Exception:
    pass

def sync_timer_locked():
  now = time.time()
  elapsed = now - state["last_tick"]
  state["last_tick"] = now
  if state["running"] and elapsed > 0:
    state["seconds"] = max(0, int(state["seconds"] - elapsed))

def apply_delta_locked(delta_seconds, gift_title="", sender="", count=1):
  sync_timer_locked()
  state["seconds"] = max(0, int(state["seconds"]) + int(delta_seconds))
  if delta_seconds >= 0:
    state["total_added"] += int(delta_seconds)
  else:
    state["total_sub"] += int(delta_seconds)
  if gift_title:
    state["last_gift"] = {
        "name": gift_title,
        "sender": sender,
        "count": count,
        "delta": delta_seconds,
    }
  save_state_locked()

def timer_loop():
  while True:
    time.sleep(1)
    with lock:
      sync_timer_locked()

threading.Thread(target=timer_loop, daemon=True).start()
tiktok_thread = None

def extract_coins(event: GiftEvent) -> int:
  gift = getattr(event, "gift", None)
  if gift is None:
    return 1
  for attr in ("diamond_count", "coins", "coin_count", "price"):
    val = getattr(gift, attr, None)
    if isinstance(val, (int, float)) and val > 0:
      return int(val)
  return 1

def run_tiktok_client(username):
  loop = asyncio.new_event_loop()
  asyncio.set_event_loop(loop)
  client = TikTokLiveClient(unique_id=f"@{username.replace('@', '')}")

  @client.on(ConnectEvent)
  async def on_connect(event: ConnectEvent):
    with lock:
      state["connected"] = True
      state["last_action"] = f"Đã kết nối live @{username}!"
      save_state_locked()

  @client.on(GiftEvent)
  async def on_gift(event: GiftEvent):
    raw_name = (getattr(event.gift, "name", "") or "Gift").strip()
    key = raw_name.lower()
    repeat = (
        event.gift.count
        if (getattr(event.gift, "streakable", False) and event.gift.count)
        else 1
    )
    sender = getattr(event.user, "nickname", "Viewer") or "Viewer"

    rule = GIFT_RULES.get(key)
    if rule:
      title = rule["name"]
      delta = rule["delta"] * repeat
    else:
      title = raw_name
      coins = extract_coins(event)
      delta = coins * repeat * SECONDS_PER_COIN

    with lock:
      apply_delta_locked(delta, gift_title=title, sender=sender, count=repeat)
      sign = "+" if delta >= 0 else ""
      state["last_action"] = f"{sender} x{repeat} {title} ({sign}{delta // 3600}h)"

  @client.on(CommentEvent)
  async def on_comment(event: CommentEvent):
    text = (event.comment or "").strip().lower()
    with lock:
      if text == "+1":
        apply_delta_locked(SECONDS_PER_COIN)
        state["last_action"] = f"{event.user.nickname}: +1 (+1h)"
      elif text == "-1":
        apply_delta_locked(-SECONDS_PER_COIN)
        state["last_action"] = f"{event.user.nickname}: -1 (-1h)"

  try:
    client.run()
  except Exception as e:
    with lock:
      state["connected"] = False
      state["last_action"] = f"Lỗi kết nối: {e}"

HTML_PAGE = """
<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Live Timer (Tên quà)</title>
  <style>
    body { background:#0d0d12; color:#fff; font-family:system-ui,sans-serif; margin:0; padding:16px; text-align:center; }
    .box { max-width:440px; margin:0 auto; background:#171720; border-radius:18px; padding:18px; }
    #timer { font-size:44px; font-weight:800; margin:8px 0; color:#00f2fe; }
    .stats { display:flex; justify-content:center; gap:10px; margin-bottom:12px; font-size:13px; }
    .pill { background:#232330; padding:6px 12px; border-radius:999px; }
    .last-gift { background:#111118; border:1px solid #2b2b3a; border-radius:10px; padding:8px 10px; font-size:13px; margin-bottom:12px; color:#ffd54f; }
    .grid { display:grid; grid-template-columns:repeat(2, 1fr); gap:8px; margin-top:12px; }
    .item { background:#111118; border:1px solid #2b2b3a; border-radius:12px; padding:10px 8px; cursor:pointer; text-align:left; }
    .item b { display:block; font-size:13px; }
    .item span { font-size:12px; color:#7ce8ff; }
    input { width:62%; padding:9px; border-radius:8px; border:1px solid #333; background:#0f0f15; color:#fff; }
    button { padding:9px 12px; border:0; border-radius:8px; font-weight:700; cursor:pointer; margin:3px; }
    .btn-red { background:#fe2c55; color:#fff; }
    .btn-green { background:#00c853; color:#fff; }
    .btn-amber { background:#ffab00; color:#000; }
    .status { font-size:12px; color:#aaa; margin-bottom:10px; }
  </style>
</head>
<body>
  <div class="box">
    <div>
      <input id="username" placeholder="ID TikTok">
      <button class="btn-red" onclick="connectLive()">Kết nối</button>
    </div>

    <div class="status" id="status">Đang tải...</div>
    <div id="timer">01:00:00</div>

    <div class="stats">
      <div class="pill" id="added">↑ +00:00:00</div>
      <div class="pill" id="sub">↓ -00:00:00</div>
    </div>

    <div class="last-gift" id="lastGift">Quà gần nhất: chưa có</div>

    <div>
      <button class="btn-green" onclick="ctrl('act=start')">▶ Bắt đầu</button>
      <button class="btn-amber" onclick="ctrl('act=pause')">⏸ Tạm dừng</button>
    </div>

    <div class="grid" id="giftGrid"></div>
  </div>

  <script>
    const GIFTS = [
      { name: "Kem ốc quế", label: "-1 Giờ", delta: -3600 },
      { name: "Túi quà", label: "-20 Giờ", delta: -20*3600 },
      { name: "Gấu ôm tim", label: "-200 Giờ", delta: -200*3600 },
      { name: "Hoa hồng", label: "+1 Giờ", delta: 3600 },
      { name: "Bắn tim tay", label: "+5 Giờ", delta: 5*3600 },
      { name: "Hoa hồng đỏ", label: "+10 Giờ", delta: 10*3600 },
      { name: "Donut", label: "+30 Giờ", delta: 30*3600 },
      { name: "Tay ôm tim", label: "+200 Giờ", delta: 200*3600 }
    ];

    function fmt(sec) {
      sec = Math.max(0, Math.floor(sec));
      const h = String(Math.floor(sec/3600)).padStart(2,'0');
      const m = String(Math.floor((sec%3600)/60)).padStart(2,'0');
      const s = String(sec%60).padStart(2,'0');
      return `${h}:${m}:${s}`;
    }

    const grid = document.getElementById("giftGrid");
    GIFTS.forEach(g => {
      const el = document.createElement("div");
      el.className = "item";
      el.innerHTML = `<b>${g.name}</b><span>${g.label}</span>`;
      el.onclick = () => ctrl(`add=${g.delta}`);
      grid.appendChild(el);
    });

    async function refresh() {
      try {
        const r = await fetch("/state");
        const d = await r.json();
        document.getElementById("timer").textContent = fmt(d.seconds);
        document.getElementById("added").textContent = "↑ +" + fmt(d.total_added || 0);
        document.getElementById("sub").textContent = "↓ -" + fmt(Math.abs(d.total_sub || 0));
        document.getElementById("status").textContent = (d.running ? "▶ " : "⏸ ") + d.last_action;
        const g = d.last_gift;
        document.getElementById("lastGift").textContent = g
          ? `Quà gần nhất: ${g.sender} x${g.count} ${g.name} (${g.delta >= 0 ? "+" : ""}${Math.floor(g.delta/3600)}h)`
          : "Quà gần nhất: chưa có";
      } catch (e) {}
    }

    async function ctrl(q) {
      await fetch("/control?" + q);
      refresh();
    }

    async function connectLive() {
      const u = document.getElementById("username").value.trim();
      if (!u) return;
      await fetch("/connect?user=" + encodeURIComponent(u));
      refresh();
    }

    setInterval(refresh, 1000);
    refresh();
  </script>
</body>
</html>
"""

@app.route("/")
def index():
  return render_template_string(HTML_PAGE)

@app.route("/health")
def health():
  return "OK", 200

@app.route("/state")
def get_state():
  with lock:
    sync_timer_locked()
    return jsonify(state)

@app.route("/connect")
def connect():
  global tiktok_thread
  user = request.args.get("user", "").strip().lstrip("@")
  if not user:
    return jsonify({"ok": False}), 400
  with lock:
    state["tiktok_user"] = user
    state["last_action"] = f"Đang kết nối @{user}..."
  tiktok_thread = threading.Thread(target=run_tiktok_client, args=(user,), daemon=True)
  tiktok_thread.start()
  return jsonify({"ok": True})

@app.route("/control")
def control():
  act = request.args.get("act")
  add = request.args.get("add")
  with lock:
    sync_timer_locked()
    if act == "start":
      state["running"] = True
    elif act == "pause":
      state["running"] = False
    if add is not None:
      apply_delta_locked(int(add))
    return jsonify({"ok": True, "seconds": state["seconds"], "running": state["running"]})

if __name__ == "__main__":
  port = int(os.environ.get("PORT", 5000))
  app.run(host="0.0.0.0", port=port)
