import os
import time
import sqlite3
from flask import Flask, request, jsonify, Response

app = Flask(__name__)

DB_PATH = os.environ.get("DB_PATH", "sync_board.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS cloud_items (
                slot_key TEXT PRIMARY KEY,
                content TEXT NOT NULL DEFAULT '',
                source_device TEXT NOT NULL DEFAULT 'main',
                updated_at INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        existing = conn.execute("SELECT COUNT(*) AS cnt FROM cloud_items").fetchone()["cnt"]
        if existing == 0:
            now = int(time.time())
            for i in range(1, 4):
                conn.execute(
                    """
                    INSERT INTO cloud_items (slot_key, content, source_device, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (str(i), "", "main", now),
                )
        conn.commit()


@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    return response


@app.route("/api/items", methods=["GET"])
def get_items():
    init_db()
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT slot_key, content, source_device, updated_at
            FROM cloud_items
            ORDER BY
                CASE WHEN slot_key GLOB '[0-9]*' THEN CAST(slot_key AS INTEGER) ELSE 999999 END ASC,
                slot_key ASC
            """
        ).fetchall()
    return jsonify({"ok": True, "items": [dict(r) for r in rows]})


@app.route("/api/items/save", methods=["POST"])
def save_item():
    init_db()
    data = request.get_json(silent=True) or {}
    slot_key = str(data.get("slot_key") or "").strip()
    if not slot_key:
        return jsonify({"ok": False, "error": "Nhập số hoặc mã trước khi lưu"}), 400

    content = str(data.get("content") or "")
    source_device = "cloud" if str(data.get("source_device", "")).lower() == "cloud" else "main"
    now = int(time.time())

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO cloud_items (slot_key, content, source_device, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(slot_key) DO UPDATE SET
                content = excluded.content,
                source_device = excluded.source_device,
                updated_at = excluded.updated_at
            """,
            (slot_key, content, source_device, now),
        )
        conn.commit()
        row = conn.execute(
            """
            SELECT slot_key, content, source_device, updated_at
            FROM cloud_items
            WHERE slot_key = ?
            """,
            (slot_key,),
        ).fetchone()

    return jsonify({"ok": True, "item": dict(row)})


@app.route("/api/items/<slot_key>", methods=["DELETE"])
def delete_item(slot_key):
    init_db()
    with get_db() as conn:
        conn.execute("DELETE FROM cloud_items WHERE slot_key = ?", (slot_key,))
        conn.commit()
    return jsonify({"ok": True})


HTML_PAGE = """<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Cloud Sync — Ghi Số & Nội Dung</title>
  <style>
    :root {
      --bg: #0b0f17;
      --card: #131a26;
      --card-2: #192232;
      --border: #263247;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --blue: #38bdf8;
      --green: #10b981;
      --red: #ef4444;
    }
    * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
    body {
      margin: 0;
      min-height: 100vh;
      background: var(--bg);
      color: var(--text);
      padding: 14px;
    }
    .wrap {
      max-width: 680px;
      margin: 0 auto;
    }
    .header {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 12px 14px;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 12px;
    }
    .title-group h1 {
      margin: 0;
      font-size: 17px;
      color: var(--blue);
    }
    .title-group p {
      margin: 2px 0 0;
      font-size: 12px;
      color: var(--muted);
    }
    .toolbar {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .device-switch {
      display: inline-flex;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 9px;
      padding: 2px;
    }
    .dev-btn {
      border: none;
      background: transparent;
      color: var(--muted);
      padding: 6px 10px;
      border-radius: 7px;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .dev-btn.active {
      background: var(--blue);
      color: #06101a;
    }
    button {
      border: none;
      border-radius: 9px;
      font-weight: 600;
      cursor: pointer;
    }
    .btn-refresh {
      background: var(--card-2);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 7px 11px;
      font-size: 12px;
    }
    .btn-save {
      background: var(--green);
      color: #04130d;
      padding: 8px 14px;
      font-size: 13px;
      font-weight: 700;
    }
    .btn-del {
      background: rgba(239, 68, 68, 0.14);
      color: #fca5a5;
      border: 1px solid rgba(239, 68, 68, 0.35);
      padding: 7px 10px;
      font-size: 12px;
    }
    .btn-copy {
      background: var(--card-2);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 7px 10px;
      font-size: 12px;
    }
    .quick-add {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 12px 14px;
      margin-bottom: 12px;
    }
    .quick-row {
      display: flex;
      gap: 8px;
      align-items: center;
    }
    .num-input {
      width: 110px;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--blue);
      border-radius: 9px;
      padding: 8px 10px;
      font-size: 14px;
      font-weight: 800;
      outline: none;
    }
    .num-input:focus, .content-box:focus {
      border-color: var(--blue);
    }
    .status-line {
      font-size: 12px;
      color: #34d399;
      margin-bottom: 10px;
      min-height: 17px;
      padding: 0 2px;
    }
    .list {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }
    .item-card {
      background: var(--card);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 12px 14px;
    }
    .item-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 8px;
    }
    .item-num {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      min-width: 38px;
      height: 30px;
      padding: 0 8px;
      border-radius: 8px;
      background: rgba(56, 189, 248, 0.14);
      border: 1px solid rgba(56, 189, 248, 0.4);
      color: var(--blue);
      font-weight: 800;
      font-size: 14px;
    }
    .item-meta {
      font-size: 11px;
      color: var(--muted);
    }
    .content-box {
      width: 100%;
      min-height: 82px;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 10px;
      padding: 10px;
      font-size: 13.5px;
      line-height: 1.45;
      resize: vertical;
      outline: none;
    }
    .item-bottom {
      display: flex;
      justify-content: flex-end;
      gap: 8px;
      margin-top: 8px;
      flex-wrap: wrap;
    }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="header">
      <div class="title-group">
        <h1>Cloud Sync</h1>
        <p>Ghi số bất kỳ + nội dung bất kỳ • Sửa qua lại giữa Máy chính & Máy cloud</p>
      </div>
      <div class="toolbar">
        <div class="device-switch">
          <button type="button" class="dev-btn active" id="btnMain" onclick="setDevice('main')">Máy chính</button>
          <button type="button" class="dev-btn" id="btnCloud" onclick="setDevice('cloud')">Máy cloud</button>
        </div>
        <button type="button" class="btn-refresh" onclick="loadItems(true)">Tải lại</button>
      </div>
    </div>

    <div class="quick-add">
      <div class="quick-row">
        <input type="text" id="newNum" class="num-input" placeholder="Số / Mã..." onkeydown="if(event.key==='Enter') createSlot()" />
        <button type="button" class="btn-save" onclick="createSlot()">+ Thêm số</button>
      </div>
    </div>

    <div class="status-line" id="statusLine">Sẵn sàng.</div>

    <div class="list" id="listBox"></div>
  </div>

  <script>
    let currentDevice = localStorage.getItem("sync_device") || "main";
    let itemsCache = [];

    function setStatus(msg, isErr = false) {
      const el = document.getElementById("statusLine");
      el.innerText = msg;
      el.style.color = isErr ? "#f87171" : "#34d399";
    }

    function setDevice(dev) {
      currentDevice = dev === "cloud" ? "cloud" : "main";
      localStorage.setItem("sync_device", currentDevice);
      document.getElementById("btnMain").classList.toggle("active", currentDevice === "main");
      document.getElementById("btnCloud").classList.toggle("active", currentDevice === "cloud");
      setStatus(`Đang ở ${currentDevice === "cloud" ? "Máy cloud" : "Máy chính"}.`);
    }

    function escapeHtml(str) {
      return (str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function formatTime(ts) {
      if (!ts) return "";
      return new Date(ts * 1000).toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
    }

    function renderItems(items) {
      itemsCache = items;
      const box = document.getElementById("listBox");
      if (!items.length) {
        box.innerHTML = `<div class="item-card" style="text-align:center;color:var(--muted);">Chưa có số nào. Nhập một số ở trên và bấm <b>+ Thêm số</b>.</div>`;
        return;
      }

      box.innerHTML = items.map((it, idx) => {
        const who = it.source_device === "cloud" ? "Máy cloud" : "Máy chính";
        const t = formatTime(it.updated_at);
        return `
          <div class="item-card">
            <div class="item-top">
              <div class="item-num">${escapeHtml(it.slot_key)}</div>
              <div class="item-meta">Cập nhật từ <b>${who}</b>${t ? " lúc " + t : ""}</div>
            </div>
            <textarea
              class="content-box"
              id="ta-${idx}"
              placeholder="Ghi link, script, chữ hoặc bất kỳ thứ gì cho số ${escapeHtml(it.slot_key)}..."
            >${escapeHtml(it.content)}</textarea>
            <div class="item-bottom">
              <button type="button" class="btn-copy" onclick="copyText(${idx})">Copy</button>
              <button type="button" class="btn-save" onclick="saveItemByIndex(${idx})">Lưu</button>
              <button type="button" class="btn-del" onclick="deleteItem('${escapeHtml(it.slot_key)}')">Xóa</button>
            </div>
          </div>
        `;
      }).join("");
    }

    async function loadItems(showMsg = false) {
      try {
        const res = await fetch("/api/items");
        const data = await res.json();
        if (data.ok) {
          renderItems(data.items || []);
          if (showMsg) setStatus("Đã tải dữ liệu mới nhất.");
        }
      } catch (e) {
        setStatus("Lỗi tải dữ liệu.", true);
      }
    }

    async function createSlot() {
      const inp = document.getElementById("newNum");
      const key = (inp.value || "").trim();
      if (!key) {
        setStatus("Hãy nhập một số bất kỳ trước.", true);
        return;
      }
      try {
        const res = await fetch("/api/items/save", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            slot_key: key,
            content: "",
            source_device: currentDevice
          })
        });
        const data = await res.json();
        if (data.ok) {
          inp.value = "";
          await loadItems(false);
          setStatus(`Đã thêm số ${key}.`);
        } else {
          setStatus(data.error || "Không thêm được.", true);
        }
      } catch (e) {
        setStatus("Lỗi kết nối.", true);
      }
    }

    async function saveItemByIndex(idx) {
      const item = itemsCache[idx];
      const ta = document.getElementById(`ta-${idx}`);
      if (!item || !ta) return;

      try {
        const res = await fetch("/api/items/save", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            slot_key: item.slot_key,
            content: ta.value,
            source_device: currentDevice
          })
        });
        const data = await res.json();
        if (data.ok) {
          await loadItems(false);
          setStatus(`Đã lưu số ${item.slot_key} (${currentDevice === "cloud" ? "từ Máy cloud" : "từ Máy chính"}).`);
        } else {
          setStatus(data.error || "Lưu lỗi.", true);
        }
      } catch (e) {
        setStatus("Lỗi kết nối khi lưu.", true);
      }
    }

    async function deleteItem(key) {
      try {
        const res = await fetch(`/api/items/${encodeURIComponent(key)}`, { method: "DELETE" });
        const data = await res.json();
        if (data.ok) {
          await loadItems(false);
          setStatus(`Đã xóa số ${key}.`);
        }
      } catch (e) {
        setStatus("Lỗi khi xóa.", true);
      }
    }

    function copyText(idx) {
      const ta = document.getElementById(`ta-${idx}`);
      if (!ta) return;
      navigator.clipboard?.writeText(ta.value).then(() => {
        setStatus("Đã copy nội dung.");
      }).catch(() => {
        ta.select();
        document.execCommand("copy");
        setStatus("Đã copy nội dung.");
      });
    }

    // Tự đồng bộ mỗi 10 giây khi không đang gõ chữ
    setInterval(() => {
      const active = document.activeElement?.tagName;
      if (active !== "TEXTAREA" && active !== "INPUT") {
        loadItems(false);
      }
    }, 10000);

    setDevice(currentDevice);
    loadItems(true);
  </script>
</body>
</html>
"""


@app.route("/")
def home():
    init_db()
    return Response(HTML_PAGE, mimetype="text/html; charset=utf-8")


if __name__ == "__main__":
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
