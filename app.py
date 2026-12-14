import os
import sqlite3
from flask import Flask, request, jsonify, Response

app = Flask(__name__)

# Đổi mã này qua biến môi trường ACCESS_PIN nếu muốn bảo mật cao hơn khi deploy
ACCESS_PIN = os.environ.get("ACCESS_PIN", "2026")
DB_PATH = os.environ.get("DB_PATH", "vault_notes.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS slot_notes (
                slot_no INTEGER PRIMARY KEY,
                title TEXT NOT NULL DEFAULT '',
                content TEXT NOT NULL DEFAULT '',
                updated_by TEXT NOT NULL DEFAULT 'main',
                updated_at INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        # Khởi tạo sẵn 5 ô số (1 -> 5) nếu bảng đang trống
        existing = conn.execute("SELECT COUNT(*) AS cnt FROM slot_notes").fetchone()["cnt"]
        if existing == 0:
            import time
            now = int(time.time())
            for i in range(1, 6):
                conn.execute(
                    "INSERT INTO slot_notes (slot_no, title, content, updated_by, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (i, f"Mục #{i}", "", "init", now),
                )
        conn.commit()


def is_authorized(req):
    if not ACCESS_PIN:
        return True
    pin = req.headers.get("X-Pin") or req.args.get("pin")
    if not pin and req.is_json:
        body = req.get_json(silent=True) or {}
        pin = body.get("pin")
    return str(pin or "") == str(ACCESS_PIN)


@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Pin"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return response


@app.route("/api/auth/verify", methods=["POST"])
def verify_pin():
    data = request.get_json(silent=True) or {}
    pin = str(data.get("pin", ""))
    if not ACCESS_PIN or pin == str(ACCESS_PIN):
        return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Sai mã PIN bảo mật"}), 401


@app.route("/api/notes", methods=["GET"])
def list_notes():
    if not is_authorized(request):
        return jsonify({"ok": False, "error": "Chưa mở khóa PIN"}), 401
    with get_db() as conn:
        rows = conn.execute(
            "SELECT slot_no, title, content, updated_by, updated_at FROM slot_notes ORDER BY slot_no ASC"
        ).fetchall()
    items = [dict(r) for r in rows]
    return jsonify({"ok": True, "items": items})


@app.route("/api/notes/save", methods=["POST"])
def save_note():
    if not is_authorized(request):
        return jsonify({"ok": False, "error": "Chưa mở khóa PIN"}), 401

    import time

    data = request.get_json(silent=True) or {}
    try:
        slot_no = int(data.get("slot_no"))
        if slot_no < 1 or slot_no > 999:
            return jsonify({"ok": False, "error": "Số thứ tự không hợp lệ"}), 400
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "Thiếu số thứ tự ô"}), 400

    title = str(data.get("title") or f"Mục #{slot_no}").strip()
    content = str(data.get("content") or "")
    device_role = "cloud" if str(data.get("device_role", "")).lower() == "cloud" else "main"
    now = int(time.time())

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO slot_notes (slot_no, title, content, updated_by, updated_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(slot_no) DO UPDATE SET
                title = excluded.title,
                content = excluded.content,
                updated_by = excluded.updated_by,
                updated_at = excluded.updated_at
            """,
            (slot_no, title, content, device_role, now),
        )
        conn.commit()
        row = conn.execute(
            "SELECT slot_no, title, content, updated_by, updated_at FROM slot_notes WHERE slot_no = ?",
            (slot_no,),
        ).fetchone()

    return jsonify({"ok": True, "item": dict(row)})


@app.route("/api/notes/<int:slot_no>", methods=["DELETE"])
def delete_note(slot_no):
    if not is_authorized(request):
        return jsonify({"ok": False, "error": "Chưa mở khóa PIN"}), 401
    with get_db() as conn:
        conn.execute("DELETE FROM slot_notes WHERE slot_no = ?", (slot_no,))
        conn.commit()
    return jsonify({"ok": True})


HTML_PAGE = """<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>TN Vault Sync — Ghi Chú & Link Cloud</title>
  <style>
    :root {
      --bg: #090d16;
      --panel: #111827;
      --panel-2: #172033;
      --border: #263248;
      --text: #f1f5f9;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --accent-2: #818cf8;
      --ok: #10b981;
      --warn: #f59e0b;
      --danger: #ef4444;
    }
    * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
    body {
      margin: 0;
      min-height: 100vh;
      background: radial-gradient(circle at top, #132038 0%, var(--bg) 55%);
      color: var(--text);
      padding: 16px;
    }
    .app {
      max-width: 720px;
      margin: 0 auto;
    }
    .topbar {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
      justify-content: space-between;
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 14px 16px;
      margin-bottom: 14px;
    }
    .brand h1 {
      margin: 0;
      font-size: 18px;
      color: var(--accent);
      letter-spacing: 0.3px;
    }
    .brand p {
      margin: 3px 0 0;
      font-size: 12px;
      color: var(--muted);
    }
    .controls-row {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .role-switch {
      display: inline-flex;
      background: var(--bg);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 3px;
    }
    .role-btn {
      border: none;
      background: transparent;
      color: var(--muted);
      padding: 6px 11px;
      border-radius: 8px;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
    }
    .role-btn.active {
      background: linear-gradient(90deg, var(--accent), var(--accent-2));
      color: #07101d;
    }
    button {
      cursor: pointer;
      border: none;
      border-radius: 10px;
      font-weight: 600;
      transition: transform 0.08s ease, opacity 0.15s ease;
    }
    button:active { transform: scale(0.98); }
    .btn-ghost {
      background: var(--panel-2);
      color: var(--text);
      border: 1px solid var(--border);
      padding: 8px 12px;
      font-size: 12px;
    }
    .btn-primary {
      background: linear-gradient(90deg, #0ea5e9, #6366f1);
      color: #fff;
      padding: 9px 14px;
      font-size: 13px;
    }
    .btn-save {
      background: linear-gradient(90deg, #10b981, #059669);
      color: #fff;
      padding: 9px 14px;
      font-size: 13px;
    }
    .btn-open {
      background: rgba(56, 189, 248, 0.14);
      color: var(--accent);
      border: 1px solid rgba(56, 189, 248, 0.35);
      padding: 8px 11px;
      font-size: 12px;
      text-decoration: none;
      border-radius: 10px;
      display: inline-flex;
      align-items: center;
    }
    .btn-danger {
      background: rgba(239, 68, 68, 0.14);
      color: #fca5a5;
      border: 1px solid rgba(239, 68, 68, 0.35);
      padding: 8px 11px;
      font-size: 12px;
    }
    .status-bar {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 14px;
      font-size: 12.5px;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
      margin-bottom: 14px;
    }
    .status-text.ok { color: #34d399; }
    .status-text.warn { color: #fbbf24; }
    .slots {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }
    .slot-card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 14px;
      box-shadow: 0 10px 24px rgba(0, 0, 0, 0.35);
    }
    .slot-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      margin-bottom: 10px;
    }
    .slot-num-wrap {
      display: flex;
      align-items: center;
      gap: 10px;
      flex: 1;
    }
    .slot-badge {
      min-width: 42px;
      height: 34px;
      border-radius: 10px;
      background: rgba(56, 189, 248, 0.14);
      border: 1px solid rgba(56, 189, 248, 0.4);
      color: var(--accent);
      font-weight: 800;
      font-size: 15px;
      display: flex;
      align-items: center;
      justify-content: center;
    }
    .slot-title-input {
      flex: 1;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 9px;
      padding: 7px 10px;
      font-size: 13px;
      font-weight: 600;
    }
    .slot-meta {
      font-size: 11px;
      color: var(--muted);
      white-space: nowrap;
    }
    .slot-content {
      width: 100%;
      min-height: 78px;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--text);
      border-radius: 12px;
      padding: 10px 12px;
      font-size: 13.5px;
      line-height: 1.5;
      resize: vertical;
      outline: none;
    }
    .slot-content:focus, .slot-title-input:focus {
      border-color: var(--accent);
    }
    .slot-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: space-between;
      align-items: center;
      margin-top: 10px;
    }
    .right-actions {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    /* Màn hình khóa PIN */
    .lock-screen {
      max-width: 380px;
      margin: 70px auto;
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 18px;
      padding: 24px;
      text-align: center;
      box-shadow: 0 18px 40px rgba(0, 0, 0, 0.55);
    }
    .lock-screen h2 {
      margin: 0 0 8px;
      font-size: 20px;
      color: var(--accent);
    }
    .lock-screen p {
      margin: 0 0 16px;
      font-size: 13px;
      color: var(--muted);
    }
    .lock-screen input {
      width: 100%;
      padding: 11px 12px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--text);
      font-size: 15px;
      text-align: center;
      letter-spacing: 3px;
      margin-bottom: 12px;
      outline: none;
    }
    .hidden { display: none !important; }
  </style>
</head>
<body>
  <!-- Màn hình khóa riêng tư -->
  <div class="lock-screen" id="lockScreen">
    <h2>🔒 Khóa Riêng Tư</h2>
    <p>Chỉ bạn mới có mã PIN để xem, ghi link và đồng bộ Cloud.</p>
    <input type="password" id="pinInput" placeholder="Nhập mã PIN..." onkeydown="if(event.key==='Enter') unlockApp()" />
    <button class="btn-primary" style="width: 100%;" onclick="unlockApp()">Mở Khóa</button>
    <div id="lockError" style="color: #f87171; font-size: 12.5px; margin-top: 10px; min-height: 18px;"></div>
  </div>

  <!-- Giao diện chính -->
  <div class="app hidden" id="mainApp">
    <div class="topbar">
      <div class="brand">
        <h1>TN Vault Cloud</h1>
        <p>Ghi số & link / ghi chú — Đồng bộ Máy chính ↔ Máy cloud</p>
      </div>
      <div class="controls-row">
        <div class="role-switch" title="Chọn thiết bị hiện tại">
          <button type="button" class="role-btn active" id="roleMain" onclick="setRole('main')">Máy chính</button>
          <button type="button" class="role-btn" id="roleCloud" onclick="setRole('cloud')">Máy cloud</button>
        </div>
        <button type="button" class="btn-primary" onclick="addNewSlot()">+ Thêm số</button>
        <button type="button" class="btn-ghost" onclick="loadNotes(true)">Tải từ Cloud</button>
        <button type="button" class="btn-ghost" onclick="lockApp()">Khóa</button>
      </div>
    </div>

    <div class="status-bar">
      <span class="status-text ok" id="statusText">Sẵn sàng đồng bộ.</span>
      <span id="roleBadge" style="font-size: 11.5px; color: var(--accent); font-weight: 700;">Chế độ: MÁY CHÍNH</span>
    </div>

    <div class="slots" id="slotsContainer"></div>
  </div>

  <script>
    const PIN_KEY = "tn_vault_pin";
    const ROLE_KEY = "tn_vault_role";
    let currentPin = localStorage.getItem(PIN_KEY) || "";
    let currentRole = localStorage.getItem(ROLE_KEY) || "main";
    let notesCache = [];

    function setStatus(msg, type = "ok") {
      const el = document.getElementById("statusText");
      el.innerText = msg;
      el.className = "status-text " + type;
    }

    function setRole(role) {
      currentRole = role === "cloud" ? "cloud" : "main";
      localStorage.setItem(ROLE_KEY, currentRole);
      document.getElementById("roleMain").classList.toggle("active", currentRole === "main");
      document.getElementById("roleCloud").classList.toggle("active", currentRole === "cloud");
      document.getElementById("roleBadge").innerText =
        currentRole === "cloud" ? "Chế độ: MÁY CLOUD" : "Chế độ: MÁY CHÍNH";
      setStatus(`Đã chuyển sang ${currentRole === "cloud" ? "Máy cloud" : "Máy chính"}.`);
    }

    async function unlockApp() {
      const inputPin = document.getElementById("pinInput").value.trim();
      const errEl = document.getElementById("lockError");
      if (!inputPin) {
        errEl.innerText = "Vui lòng nhập mã PIN.";
        return;
      }
      try {
        const res = await fetch("/api/auth/verify", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ pin: inputPin })
        });
        const data = await res.json();
        if (data.ok) {
          currentPin = inputPin;
          localStorage.setItem(PIN_KEY, currentPin);
          errEl.innerText = "";
          showMainApp();
          await loadNotes(true);
        } else {
          errEl.innerText = data.error || "Mã PIN không đúng.";
        }
      } catch (e) {
        errEl.innerText = "Không kết nối được tới máy chủ.";
      }
    }

    function lockApp() {
      currentPin = "";
      localStorage.removeItem(PIN_KEY);
      document.getElementById("pinInput").value = "";
      document.getElementById("mainApp").classList.add("hidden");
      document.getElementById("lockScreen").classList.remove("hidden");
    }

    function showMainApp() {
      document.getElementById("lockScreen").classList.add("hidden");
      document.getElementById("mainApp").classList.remove("hidden");
      setRole(currentRole);
    }

    function escapeHtml(str) {
      return (str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function extractFirstUrl(text) {
      const match = (text || "").match(/https?:\\/\\/[^\\s]+/i);
      return match ? match[0] : "";
    }

    function formatTime(ts) {
      if (!ts) return "";
      const d = new Date(ts * 1000);
      return d.toLocaleTimeString("vi-VN", { hour: "2-digit", minute: "2-digit" });
    }

    function renderNotes(items) {
      notesCache = items;
      const container = document.getElementById("slotsContainer");
      if (!items.length) {
        container.innerHTML = `<div class="slot-card" style="text-align:center;color:var(--muted);">Chưa có ô số nào. Bấm <b>+ Thêm số</b> để tạo.</div>`;
        return;
      }

      container.innerHTML = items.map(item => {
        const url = extractFirstUrl(item.content);
        const byLabel = item.updated_by === "cloud" ? "Cloud" : "Máy chính";
        const timeStr = formatTime(item.updated_at);
        return `
          <div class="slot-card" data-slot="${item.slot_no}">
            <div class="slot-header">
              <div class="slot-num-wrap">
                <div class="slot-badge">${item.slot_no}</div>
                <input
                  type="text"
                  class="slot-title-input"
                  id="title-${item.slot_no}"
                  value="${escapeHtml(item.title)}"
                  placeholder="Tên gợi nhớ (tùy chọn)..."
                />
              </div>
              <div class="slot-meta">Lưu bởi: <b>${byLabel}</b>${timeStr ? " • " + timeStr : ""}</div>
            </div>

            <textarea
              class="slot-content"
              id="content-${item.slot_no}"
              placeholder="Nhập link hoặc ghi chú bất kỳ cho số ${item.slot_no}..."
            >${escapeHtml(item.content)}</textarea>

            <div class="slot-actions">
              <div>
                ${url ? `<a class="btn-open" href="${escapeHtml(url)}" target="_blank" rel="noopener noreferrer">Mở link ↗</a>` : `<span style="font-size:11.5px;color:var(--muted);">Ghi chú / Link</span>`}
              </div>
              <div class="right-actions">
                <button type="button" class="btn-ghost" onclick="copySlot(${item.slot_no})">Copy</button>
                <button type="button" class="btn-save" onclick="saveSlot(${item.slot_no})">Lưu & Lên Cloud</button>
                <button type="button" class="btn-danger" onclick="deleteSlot(${item.slot_no})">Xóa</button>
              </div>
            </div>
          </div>
        `;
      }).join("");
    }

    async function loadNotes(showToast = false) {
      try {
        const res = await fetch("/api/notes", {
          headers: { "X-Pin": currentPin }
        });
        if (res.status === 401) {
          lockApp();
          return;
        }
        const data = await res.json();
        if (data.ok) {
          renderNotes(data.items || []);
          if (showToast) {
            setStatus("Đã đồng bộ dữ liệu mới nhất từ Cloud.", "ok");
          }
        }
      } catch (e) {
        setStatus("Lỗi khi tải dữ liệu từ Cloud.", "warn");
      }
    }

    async function saveSlot(slotNo) {
      const titleEl = document.getElementById(`title-${slotNo}`);
      const contentEl = document.getElementById(`content-${slotNo}`);
      const title = titleEl ? titleEl.value.trim() : `Mục #${slotNo}`;
      const content = contentEl ? contentEl.value : "";

      setStatus(`Đang lưu số ${slotNo} lên Cloud...`, "warn");
      try {
        const res = await fetch("/api/notes/save", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Pin": currentPin
          },
          body: JSON.stringify({
            slot_no: slotNo,
            title: title || `Mục #${slotNo}`,
            content: content,
            device_role: currentRole
          })
        });
        const data = await res.json();
        if (data.ok) {
          await loadNotes(false);
          setStatus(`Đã lưu số ${slotNo} (${currentRole === "cloud" ? "từ Máy cloud" : "từ Máy chính"}) — sẵn sàng đồng bộ.`, "ok");
        } else {
          setStatus(data.error || "Lưu thất bại.", "warn");
        }
      } catch (e) {
        setStatus("Lỗi kết nối khi lưu lên Cloud.", "warn");
      }
    }

    async function addNewSlot() {
      const maxSlot = notesCache.reduce((max, it) => Math.max(max, Number(it.slot_no) || 0), 0);
      const nextSlot = maxSlot + 1;
      setStatus(`Đang tạo ô số ${nextSlot}...`, "warn");
      try {
        const res = await fetch("/api/notes/save", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Pin": currentPin
          },
          body: JSON.stringify({
            slot_no: nextSlot,
            title: `Mục #${nextSlot}`,
            content: "",
            device_role: currentRole
          })
        });
        const data = await res.json();
        if (data.ok) {
          await loadNotes(false);
          setStatus(`Đã thêm ô số ${nextSlot}.`, "ok");
        }
      } catch (e) {
        setStatus("Không thể thêm ô mới.", "warn");
      }
    }

    async function deleteSlot(slotNo) {
      try {
        const res = await fetch(`/api/notes/${slotNo}`, {
          method: "DELETE",
          headers: { "X-Pin": currentPin }
        });
        const data = await res.json();
        if (data.ok) {
          await loadNotes(false);
          setStatus(`Đã xóa ô số ${slotNo}.`, "ok");
        }
      } catch (e) {
        setStatus("Lỗi khi xóa ô.", "warn");
      }
    }

    function copySlot(slotNo) {
      const contentEl = document.getElementById(`content-${slotNo}`);
      if (!contentEl) return;
      navigator.clipboard?.writeText(contentEl.value).then(() => {
        setStatus(`Đã sao chép nội dung ô số ${slotNo}.`, "ok");
      }).catch(() => {
        contentEl.select();
        document.execCommand("copy");
        setStatus(`Đã sao chép nội dung ô số ${slotNo}.`, "ok");
      });
    }

    // Tự động làm mới nhẹ mỗi 15 giây để bắt thay đổi từ máy kia
    setInterval(() => {
      if (currentPin) {
        const activeTag = document.activeElement?.tagName;
        if (activeTag !== "TEXTAREA" && activeTag !== "INPUT") {
          loadNotes(false);
        }
      }
    }, 15000);

    // Khởi động
    if (currentPin) {
      showMainApp();
      loadNotes(true);
    }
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
