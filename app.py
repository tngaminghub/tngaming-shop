import os
import time
import uuid
from flask import Flask, request, jsonify, Response

app = Flask(__name__)

API_SECRET = "tngaming_secret_2026"
donations = []

HTML_PAGE = """<!DOCTYPE html>
<html lang="vi">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Donate - TN Gaming</title>
  <style>
    * { box-sizing: border-box; font-family: system-ui, -apple-system, sans-serif; }
    body {
      margin: 0;
      min-height: 100vh;
      background: #0b0e14;
      color: #f8fafc;
      display: flex;
      justify-content: center;
      align-items: center;
      padding: 16px;
    }
    .card {
      width: 100%;
      max-width: 420px;
      background: #141923;
      border: 1px solid #263042;
      border-radius: 16px;
      padding: 20px;
      box-shadow: 0 12px 32px rgba(0, 0, 0, 0.5);
    }
    h2 {
      margin: 0 0 6px;
      font-size: 22px;
      text-align: center;
      color: #38bdf8;
    }
    .sub {
      text-align: center;
      font-size: 13px;
      color: #94a3b8;
      margin-bottom: 16px;
    }
    label {
      display: block;
      font-size: 13px;
      margin: 10px 0 6px;
      color: #cbd5e1;
    }
    input, textarea {
      width: 100%;
      padding: 11px 12px;
      border-radius: 10px;
      border: 1px solid #334155;
      background: #0d1118;
      color: #fff;
      font-size: 14px;
      outline: none;
    }
    input:focus, textarea:focus {
      border-color: #38bdf8;
    }
    .presets {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin-top: 8px;
    }
    .presets button {
      padding: 8px 4px;
      border-radius: 8px;
      border: 1px solid #334155;
      background: #1c2433;
      color: #e2e8f0;
      font-size: 13px;
      cursor: pointer;
    }
    .presets button:hover {
      border-color: #38bdf8;
      color: #38bdf8;
    }
    .btn-main, .btn-send {
      width: 100%;
      margin-top: 14px;
      padding: 12px;
      border: none;
      border-radius: 10px;
      font-weight: 700;
      font-size: 15px;
      cursor: pointer;
      color: #fff;
    }
    .btn-main {
      background: linear-gradient(90deg, #0ea5e9, #6366f1);
    }
    .btn-send {
      background: linear-gradient(90deg, #10b981, #059669);
      margin-top: 10px;
    }
    .qr-box {
      display: none;
      margin-top: 16px;
      padding-top: 14px;
      border-top: 1px dashed #334155;
      text-align: center;
    }
    .qr-box img {
      width: 220px;
      max-width: 100%;
      border-radius: 12px;
      background: #fff;
      padding: 8px;
    }
    .bank-info {
      margin-top: 10px;
      font-size: 13px;
      line-height: 1.6;
      color: #cbd5e1;
      background: #0d1118;
      padding: 10px;
      border-radius: 10px;
      text-align: left;
    }
    .highlight { color: #38bdf8; font-weight: 700; }
    .status-msg {
      margin-top: 10px;
      font-size: 13px;
      text-align: center;
      color: #34d399;
      min-height: 18px;
    }
  </style>
</head>
<body>
  <div class="card">
    <h2>Ủng Hộ TN Gaming</h2>
    <div class="sub">Nhập thông tin, quét QR và gửi lên App</div>

    <label>ID người dùng / Tên</label>
    <input type="text" id="userId" placeholder="VD: ID12345 hoặc tên của bạn..." />

    <label>Số tiền (VNĐ)</label>
    <input type="number" id="amount" value="20000" min="1000" step="1000" />
    <div class="presets">
      <button type="button" onclick="setAmount(10000)">10K</button>
      <button type="button" onclick="setAmount(20000)">20K</button>
      <button type="button" onclick="setAmount(50000)">50K</button>
      <button type="button" onclick="setAmount(100000)">100K</button>
    </div>

    <label>Lời nhắn</label>
    <textarea id="message" rows="2" placeholder="Nhập lời nhắn cảm ơn..."></textarea>

    <button type="button" class="btn-main" onclick="createOrderAndQR()">Tạo Mã QR</button>

    <div class="qr-box" id="qrBox">
      <img id="qrImg" src="" alt="QR Chuyển Khoản" />
      <div class="bank-info">
        <div>Ngân hàng: <span class="highlight">MB Bank</span></div>
        <div>Số tài khoản: <span class="highlight">0383549256</span></div>
        <div>Chủ TK: <span class="highlight">NGUYEN VAN TIEN</span></div>
        <div>Mã đơn / Nội dung CK: <span class="highlight" id="transferNote"></span></div>
      </div>
      <button type="button" class="btn-send" onclick="pushToApp()">Đã Chuyển Khoản - Hiện Lên App</button>
    </div>

    <div class="status-msg" id="statusMsg"></div>
  </div>

  <script>
    const BANK_ID = "MB";
    const ACCOUNT_NO = "0383549256";
    const ACCOUNT_NAME = "NGUYEN VAN TIEN";
    let currentOrder = null;

    function setAmount(val) {
      document.getElementById("amount").value = val;
    }

    function cleanAscii(str) {
      return (str || "")
        .normalize("NFD")
        .replace(/[\\u0300-\\u036f]/g, "")
        .replace(/[^a-zA-Z0-9 ]/g, "")
        .trim();
    }

    async function createOrderAndQR() {
      const rawUser = document.getElementById("userId").value.trim() || "Khach";
      const amount = parseInt(document.getElementById("amount").value, 10) || 10000;
      const message = document.getElementById("message").value.trim();
      const statusEl = document.getElementById("statusMsg");
      statusEl.innerText = "Đang tạo mã QR...";

      let orderId = "DN" + Math.floor(100000 + Math.random() * 900000);

      try {
        const res = await fetch("/api/donate/create", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            user_id: rawUser,
            name: rawUser,
            amount: amount,
            message: message
          })
        });
        const data = await res.json();
        if (data.ok && data.order) {
          currentOrder = data.order;
          orderId = data.order.id;
        } else {
          currentOrder = { id: orderId, user_id: rawUser, name: rawUser, amount, message };
        }
      } catch (e) {
        currentOrder = { id: orderId, user_id: rawUser, name: rawUser, amount, message };
      }

      const note = cleanAscii(`${orderId} ${rawUser} ${message}`).slice(0, 50);
      const qrUrl = `https://img.vietqr.io/image/${BANK_ID}-${ACCOUNT_NO}-compact2.png?amount=${amount}&addInfo=${encodeURIComponent(note)}&accountName=${encodeURIComponent(ACCOUNT_NAME)}`;

      document.getElementById("qrImg").src = qrUrl;
      document.getElementById("transferNote").innerText = note;
      document.getElementById("qrBox").style.display = "block";
      statusEl.innerText = "Đã tạo mã QR. Quét xong bấm nút bên dưới để đẩy lên App.";
    }

    async function pushToApp() {
      const statusEl = document.getElementById("statusMsg");
      const rawUser = document.getElementById("userId").value.trim() || "Khach";
      const amount = parseInt(document.getElementById("amount").value, 10) || 10000;
      const message = document.getElementById("message").value.trim();

      const payload = {
        order_id: currentOrder ? currentOrder.id : null,
        user_id: rawUser,
        name: rawUser,
        amount: amount,
        message: message
      };

      try {
        const res = await fetch("/api/donate/push", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(payload)
        });
        const data = await res.json();
        if (data.ok) {
          statusEl.innerText = "Đã gửi thông tin lên App! Đang chờ App hiển thị...";
        } else {
          statusEl.innerText = "Gửi chưa thành công: " + (data.error || "");
        }
      } catch (e) {
        statusEl.innerText = "Lỗi kết nối tới server.";
      }
    }
  </script>
</body>
</html>
"""

@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, x-secret"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response

@app.route("/")
def home():
    return Response(HTML_PAGE, mimetype="text/html; charset=utf-8")

# Tạo đơn chờ khi bấm Tạo Mã QR
@app.route("/api/donate/create", methods=["POST"])
def create_donate():
    data = request.get_json(silent=True) or {}
    user_id = str(data.get("user_id") or data.get("name") or "Khach").strip()
    order_id = "DN" + uuid.uuid4().hex[:6].upper()
    item = {
        "id": order_id,
        "user_id": user_id,
        "name": str(data.get("name") or user_id).strip(),
        "amount": int(data.get("amount", 10000) or 10000),
        "message": str(data.get("message", "")).strip(),
        "status": "PENDING",
        "shown_on_app": False,
        "created_at": int(time.time())
    }
    donations.append(item)
    return jsonify({"ok": True, "order": item})

# Đẩy đơn lên hàng đợi để App lấy về hiện ngay (có thể gọi từ nút trên web hoặc từ webhook/tool ngoài)
@app.route("/api/donate/push", methods=["POST"])
def push_donate():
    data = request.get_json(silent=True) or {}
    order_id = data.get("order_id")
    user_id = str(data.get("user_id") or data.get("name") or "Khach").strip()
    name = str(data.get("name") or user_id).strip()
    amount = int(data.get("amount", 10000) or 10000)
    message = str(data.get("message", "")).strip()

    if order_id:
        for d in donations:
            if d["id"] == order_id:
                d["user_id"] = user_id
                d["name"] = name
                d["amount"] = amount
                d["message"] = message
                d["status"] = "PAID"
                d["shown_on_app"] = False
                return jsonify({"ok": True, "order": d})

    item = {
        "id": "DN" + uuid.uuid4().hex[:6].upper(),
        "user_id": user_id,
        "name": name,
        "amount": amount,
        "message": message,
        "status": "PAID",
        "shown_on_app": False,
        "created_at": int(time.time())
    }
    donations.append(item)
    return jsonify({"ok": True, "order": item})

# App của bạn gọi GET này để nhận dữ liệu (user_id, name, amount, message)
@app.route("/api/app/poll", methods=["GET"])
def poll_for_app():
    new_items = [d for d in donations if d["status"] == "PAID" and not d["shown_on_app"]]
    return jsonify({"ok": True, "count": len(new_items), "items": new_items})

# App gọi POST này sau khi đã hiện giao diện & đọc giọng nói cảm ơn xong
@app.route("/api/app/ack/<order_id>", methods=["POST"])
def ack_donation(order_id):
    for d in donations:
        if d["id"] == order_id:
            d["shown_on_app"] = True
            return jsonify({"ok": True})
    return jsonify({"ok": False, "error": "Khong tim thay don"}), 404

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
