from datetime import datetime
import json
import os
import random
import urllib.parse
import urllib.request
from flask import Flask, flash, jsonify, redirect, render_template_string, request, session, url_for

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'ga_gaming_roblox_full_option_2026')

UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '8818555905:AAGFfnQhNpSQ0jC20X5IsZ0WVAVQImJVkM4')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', '8976860826')

# Thông tin mặc định tự động điền cho VietQR (có thể đổi qua Environment trên Render)
DEFAULT_BANK = os.environ.get('VIETQR_BANK', 'MB')
DEFAULT_ACC_NO = os.environ.get('VIETQR_ACC_NO', '')
DEFAULT_ACC_NAME = os.environ.get('VIETQR_ACC_NAME', '')


def send_telegram_notification(message):
  try:
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        'chat_id': TELEGRAM_CHAT_ID,
        'text': message,
        'parse_mode': 'HTML'
    }
    data = urllib.parse.urlencode(payload).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST')
    with urllib.request.urlopen(req, timeout=5) as response:
      pass
  except Exception as e:
    print(f"Lỗi gửi Telegram: {e}")


users = {
    'admin': {
        'password': '123',
        'role': 'admin',
        'balance': 500000,
        'total_deposited': 0,
    },
    'player1': {
        'password': '123',
        'role': 'user',
        'balance': 50050,
        'total_deposited': 100000,
    },
}

products = [
    {
        'id': 1276,
        'name': 'ACC BLOX FRUITS TỘC V4 FULL GEAR, KITSUNE',
        'category': 'tuichon',
        'desc': 'Acc max level, full trang bị xịn, haki cực mạnh',
        'price': 30000,
        'images': [
            'https://i.ibb.co/Z1Yck7SH/7475196962448704520-avatar-png.png'
        ],
        'game_accs': [
            'bloxfruit_1276_1@gmail.com | Pass123',
            'bloxfruit_1276_2@gmail.com | Pass456',
        ],
    },
]

cay_thue_services = [
    {
        'id': 1,
        'name': 'Cày Max Level (Level 1 -> Max)',
        'price': 50000,
        'desc': 'Cày nhanh gọn, an toàn, không dùng tool bẩn nguy hiểm.'
    }
]

cay_thue_status = {
    'is_ready': True,
    'current_task': 'Đang trống, sẵn sàng nhận đơn mới!'
}

private_cai_cuoc_db = []
coupons_db = [
    {
        'id': 1,
        'code': 'GIAM5K',
        'discount_amount': 5000,
        'expiry_date': datetime.now().timestamp() + (7 * 86400),
        'max_uses': 10,
        'used_count': 0,
        'is_active': True
    }
]

cards_queue = []
purchase_history = []
visitors_history = []
messages_db = [
    {
        'user': 'player1',
        'sender': 'admin',
        'message': 'Chào bạn, shop hỗ trợ gì cho bạn?',
    }
]

BASE_HTML = """
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>GA GAMING ROBLOX - Shop Uy Tín & Tự Động</title>
    <link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-color: #0b0c10;
            --card-bg: #151823;
            --border-color: #232738;
            --primary: #ff4757;
            --primary-hover: #ff6b81;
            --accent: #ffa502;
            --success: #2ed573;
            --text-main: #ffffff;
            --text-secondary: #8f9bb3;
        }
        body { background-color: var(--bg-color); color: var(--text-main); font-family: 'Poppins', sans-serif; margin: 0; padding-bottom: 70px; }
        header { background: #12151f; border-bottom: 1px solid var(--border-color); padding: 12px 20px; display: flex; justify-content: space-between; align-items: center; position: sticky; top: 0; z-index: 1000; }
        .logo-area { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 16px; color: var(--primary); text-decoration: none; }
        .logo-area img { width: 36px; height: 36px; border-radius: 50%; border: 2px solid var(--primary); object-fit: cover; }
        .menu-btn { background: none; border: none; color: white; font-size: 22px; cursor: pointer; }
        .drawer { position: fixed; top: 0; right: -280px; width: 280px; height: 100%; background: #151823; border-left: 1px solid var(--border-color); z-index: 2000; transition: 0.3s ease; padding: 20px; box-sizing: border-box; }
        .drawer.open { right: 0; }
        .drawer-close { background: none; border: none; color: white; font-size: 20px; float: right; cursor: pointer; margin-bottom: 20px; }
        .drawer a { display: block; padding: 12px 15px; color: white; text-decoration: none; font-weight: 500; border-radius: 8px; margin-bottom: 8px; background: #1f2437; font-size: 14px; }
        .drawer a:hover { background: var(--primary); }
        .notice-banner { background: linear-gradient(90deg, #1f2437, #151823); border: 1px solid var(--border-color); padding: 12px 15px; border-radius: 10px; margin: 15px 15px 5px 15px; font-size: 13px; line-height: 1.5; color: #d1d5db; }
        .notice-banner b { color: var(--accent); }
        .social-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; padding: 15px; }
        .social-item { background: var(--card-bg); border: 1px solid var(--border-color); border-radius: 12px; padding: 12px; text-align: center; text-decoration: none; color: white; font-size: 12px; font-weight: 500; display: flex; flex-direction: column; align-items: center; gap: 6px; transition: 0.2s; }
        .social-item:hover { border-color: var(--primary); }
        .social-item img { width: 32px; height: 32px; border-radius: 8px; object-fit: cover; }
        .container { padding: 10px 15px; max-width: 1100px; margin: auto; }
        .card { background: var(--card-bg); border: 1px solid var(--border-color); border-radius: 14px; padding: 20px; margin-bottom: 20px; box-shadow: 0 8px 25px rgba(0,0,0,0.3); position: relative; }
        .product-title { color: var(--text-main); font-weight: 600; font-size: 15px; margin-bottom: 5px; }
        .price { color: var(--primary); font-size: 18px; font-weight: 700; margin: 10px 0; }
        .btn { background: linear-gradient(135deg, #ff4757, #ff6b81); color: white; border: none; padding: 10px; width: 100%; border-radius: 8px; font-weight: 600; cursor: pointer; text-align: center; display: block; text-decoration: none; box-sizing: border-box; transition: all 0.3s ease; }
        .btn-delete { background: rgba(255,71,87,0.2); border: 1px solid var(--primary); color: var(--primary-hover); padding: 5px 12px; border-radius: 6px; font-size: 12px; font-weight: 600; text-decoration: none; display: inline-flex; align-items: center; gap: 5px; }
        input, select, textarea { width: 100%; padding: 12px 15px; margin: 10px 0; background: #12131c; border: 1px solid var(--border-color); color: white; border-radius: 8px; box-sizing: border-box; font-family: 'Poppins', sans-serif; font-size: 14px; }
        .alert { background: rgba(255,71,87,0.15); border: 1px solid var(--primary); color: #ff6b81; padding: 12px 20px; border-radius: 10px; margin-bottom: 20px; text-align: center; font-weight: 500; }
        .top-user-item { display: flex; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid var(--border-color); font-size: 14px; align-items: center; }
        .chat-box { background: #12131c; border: 1px solid var(--border-color); border-radius: 10px; padding: 12px; max-height: 220px; overflow-y: auto; margin-bottom: 12px; }
        .chat-msg { margin-bottom: 10px; font-size: 13px; line-height: 1.4; }
        .chat-msg.user { color: #70a1ff; text-align: right; }
        .chat-msg.admin { color: var(--success); text-align: left; }
        .bottom-nav { position: fixed; bottom: 0; left: 0; width: 100%; background: #12151f; border-top: 1px solid var(--border-color); display: flex; justify-content: space-around; padding: 10px 0; z-index: 1000; }
        .bottom-item { color: var(--text-secondary); text-decoration: none; font-size: 11px; display: flex; flex-direction: column; align-items: center; gap: 3px; font-weight: 500; }
        .bottom-item.active, .bottom-item:hover { color: var(--primary); }
        .bottom-item .avatar-circle { width: 32px; height: 32px; background: var(--accent); border-radius: 50%; display: flex; align-items: center; justify-content: center; color: black; font-weight: bold; margin-top: -15px; border: 2px solid #12151f; }
        .modal { display: none; position: fixed; z-index: 3000; left: 0; top: 0; width: 100%; height: 100%; background-color: rgba(0,0,0,0.85); justify-content: center; align-items: center; }
        .modal-content { background: var(--card-bg); padding: 20px; border-radius: 12px; border: 1px solid var(--border-color); max-width: 480px; width: 92%; text-align: center; position: relative; max-height: 85vh; display: flex; flex-direction: column; }
        .close-modal { position: absolute; top: 10px; right: 15px; font-size: 24px; color: white; cursor: pointer; background: none; border: none; z-index: 10; }
        .modal-body { overflow-y: auto; margin-top: 10px; display: flex; flex-direction: column; gap: 12px; }
        .modal-body img { width: 100%; max-height: 320px; object-fit: contain; border-radius: 8px; border: 1px solid var(--border-color); background: #0b0c10; }

        /* VietQR Box */
        .qr-box { display: none; margin-top: 18px; text-align: center; background: #fff; color: #111; padding: 16px; border-radius: 12px; }
        .qr-box img { width: 100%; max-width: 260px; border-radius: 8px; display: block; margin: 0 auto; }
        .qr-details { text-align: left; font-size: 13px; margin-top: 10px; background: #f4f6f8; padding: 10px; border-radius: 8px; line-height: 1.6; }
        .btn-row { display: flex; gap: 10px; margin-top: 12px; }
        .btn-sub { flex: 1; padding: 10px; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; font-size: 13px; }
        .btn-download { background: #0068ff; color: #fff; }
        .btn-copy { background: #333; color: #fff; }
    </style>
</head>
<body>
    <header>
        <a href="/" class="logo-area">
            <img src="https://i.ibb.co/Z1Yck7SH/7475196962448704520-avatar-png.png" alt="Logo">
            <span>GA GAMING ROBLOX</span>
        </a>
        <button class="menu-btn" onclick="toggleDrawer()">☰</button>
    </header>

    <div class="drawer" id="mobileDrawer">
        <button class="drawer-close" onclick="toggleDrawer()">✕</button>
        {% if 'username' in session and session['username'] in users %}
            <a href="#" style="background: rgba(46,213,115,0.2); color: var(--success);">Số dư: {{ "{:,.0f}".format(users[session['username']]['balance']) }}đ</a>
            <a href="/lich-su">📜 Lịch sử giao dịch</a>
            <a href="/doi-mat-khau">🔒 Đổi mật khẩu</a>
            {% if session.get('role') == 'admin' %}
                <a href="/admin">⚙️ Trang Quản Trị Admin</a>
            {% endif %}
            <a href="/logout" style="background: #e74c3c;">Đăng xuất</a>
        {% else %}
            <a href="/login">🔑 Đăng nhập hệ thống</a>
            <a href="/register">📝 Đăng ký tài khoản</a>
        {% endif %}
    </div>

    <div class="notice-banner">
        <b>100% ACC BÊN MÌNH ĐỀU LÀ ROBLOX QUỐC TẾ NHÉ.</b><br>
        Khi đăng nhập tài khoản Roblox, hệ thống sẽ yêu cầu xác minh 2 bước (2FA). Hãy tạo mã Backup Code theo video hướng dẫn để vào shop nhận acc tự động siêu tốc!
    </div>

    <div class="social-grid">
        <a href="https://www.youtube.com/@e_hahe" target="_blank" class="social-item">
            <img src="https://upload.wikimedia.org/wikipedia/commons/0/09/YouTube_full-color_icon_%282017%29.svg" alt="YT">
            Youtube mình
        </a>
        <a href="https://www.tiktok.com/@idollatao" target="_blank" class="social-item">
            <img src="https://sf16-scmcdn-va.ibytedtos.com/obj/eden-va/uv_ln7wvj/ljhwZthlaukjlkulzlp/tiktok-icon-2.png" alt="TikTok">
            TikTok Minh
        </a>
    </div>

    <div class="container">
        {% with messages = get_flashed_messages() %}
          {% if messages %}
            {% for message in messages %}
              <div class="alert">{{ message }}</div>
            {% endfor %}
          {% endif %}
        {% endwith %}
        {{ content | safe }}
    </div>

    <div id="imageModal" class="modal">
        <div class="modal-content">
            <button class="close-modal" onclick="closeImageModal()">×</button>
            <h3 id="modalTitle" style="color: var(--primary); margin-top: 0; font-size: 16px;">Tất Cả Ảnh Sản Phẩm</h3>
            <div class="modal-body" id="modalImagesContainer"></div>
        </div>
    </div>

    <div class="bottom-nav">
        <a href="/" class="bottom-item active" style="width: 100%;">
            <div class="avatar-circle">👤</div>
            <span>Trang chủ</span>
        </a>
    </div>

    <script>
        function toggleDrawer() {
            document.getElementById('mobileDrawer').classList.toggle('open');
        }
        function openImageModal(imagesListJson, title) {
            document.getElementById('modalTitle').innerText = title;
            let container = document.getElementById('modalImagesContainer');
            container.innerHTML = "";
            try {
                let images = JSON.parse(imagesListJson);
                if (images && images.length > 0) {
                    images.forEach((imgUrl) => {
                        let imgElem = document.createElement('img');
                        imgElem.src = imgUrl;
                        container.appendChild(imgElem);
                    });
                } else {
                    container.innerHTML = "<p style='color: var(--text-secondary);'>Không có ảnh nào.</p>";
                }
            } catch(e) {
                container.innerHTML = "<p style='color: var(--primary);'>Lỗi tải danh sách ảnh.</p>";
            }
            document.getElementById('imageModal').style.display = 'flex';
        }
        function closeImageModal() {
            document.getElementById('imageModal').style.display = 'none';
        }
    </script>
</body>
</html>
"""


@app.route('/')
def index():
  visitor_ip = request.headers.get('X-Forwarded-For', request.remote_addr)
  current_time = datetime.now().strftime('%d/%m/%Y %H:%M:%S')
  visitors_history.insert(0, {'ip': visitor_ip, 'time': current_time})
  if len(visitors_history) > 50:
    visitors_history.pop()

  sorted_users = sorted(users.items(), key=lambda x: x[1].get('total_deposited', 0), reverse=True)
  top_html = ''
  rank = 1
  for uname, udata in sorted_users:
    if udata.get('total_deposited', 0) > 0:
      medal = '🥇' if rank == 1 else ('🥈' if rank == 2 else ('🥉' if rank == 3 else f'#{rank}'))
      top_html += f'<div class="top-user-item"><span><b>{medal}</b> {uname}</span><span style="color: var(--accent); font-weight: 600;">{udata.get("total_deposited", 0):,}đ</span></div>'
      rank += 1
  if not top_html:
    top_html = '<p style="color: var(--text-secondary); text-align: center; font-size: 13px;">Chưa có dữ liệu nạp tiền.</p>'

  chat_html = ''
  if 'username' in session and session.get('role') != 'admin':
    curr_user = session['username']
    user_msgs = [m for m in messages_db if m['user'] == curr_user]
    msgs_render = ''
    if not user_msgs:
      msgs_render = '<p style="color: #777; font-size: 12px; text-align: center;">Chưa có tin nhắn, hãy chat với admin nếu cần hỗ trợ!</p>'
    else:
      for m in user_msgs:
        sender_label = 'Bạn' if m['sender'] == curr_user else 'Admin'
        css_class = 'user' if m['sender'] == curr_user else 'admin'
        msgs_render += f'<div class="chat-msg {css_class}"><b>{sender_label}:</b> {m["message"]}</div>'
    chat_html = f'<div class="card" style="border: 1px solid var(--primary);"><h3 style="color: var(--primary); margin-top: 0;">💬 Hỗ Trợ Trực Tuyến</h3><div class="chat-box">{msgs_render}</div><form action="/send-message" method="POST"><input type="text" name="message" placeholder="Nhập tin nhắn cho Admin..." required style="margin: 0 0 10px 0;"><button type="submit" class="btn rgb-btn" style="padding: 8px; font-size: 13px;">GỬI TIN NHẮN</button></form></div>'

  products_html = ''
  for p in products:
    stock_count = len(p.get('game_accs', []))
    pid = p['id']
    pname = p.get('name', '')
    pprice = p.get('price', 0)
    pdesc = p.get('desc', '')

    action_btn = f'<button onclick="buyProduct({pid}, \'{pname}\', {pprice})" class="btn rgb-btn" style="margin-top: 15px;">🛒 MUA NGAY</button>'

    images_list = p.get('images', [])
    if not isinstance(images_list, list) or len(images_list) == 0 or not images_list[0]:
      images_list = ['https://i.ibb.co/Z1Yck7SH/7475196962448704520-avatar-png.png']

    thumb_img = images_list[0]
    images_json_str = json.dumps(images_list).replace('"', '&quot;')

    img_tag = f'<img src="{thumb_img}" onclick="openImageModal(\'{images_json_str}\', \'{pname}\')" style="width: 100%; height: 130px; object-fit: cover; border-radius: 10px; margin-bottom: 10px; border: 1px solid var(--border-color); cursor: pointer;" title="Bấm vào để xem tất cả ảnh">' if thumb_img else ''
    delete_btn = f'<div style="position: absolute; top: 15px; right: 15px;"><a href="/admin/delete/{pid}" class="btn-delete" onclick="return confirm(\'Xóa sản phẩm này?\');">🗑️ XÓA</a></div>' if session.get('role') == 'admin' else ''

    products_html += f'<div class="card" style="display: flex; flex-direction: column; justify-content: space-between;">{delete_btn}<div>{img_tag}<div style="color: var(--text-secondary); font-size: 11px; font-weight: 600;">MÃ SÓ: #{pid}</div><div class="product-title">{pname}</div><p style="color: var(--text-secondary); font-size: 12px; line-height: 1.4;">{pdesc}</p></div><div><div style="display: flex; justify-content: space-between; align-items: center; margin-top: 10px;"><span style="font-size: 12px; color: var(--text-secondary);">Kho: <b style="color: white;">{stock_count}</b></span><span class="price">{pprice:,}đ</span></div>{action_btn}</div></div>'

  status_badge = '<span style="color: var(--success); font-weight: bold;">🟢 Đang sẵn sàng nhận đơn</span>' if cay_thue_status['is_ready'] else '<span style="color: var(--primary); font-weight: bold;">🔴 Đang bận (Vui lòng đợi)</span>'
  status_note_box = f'<div style="background: #12131c; padding: 10px; border-radius: 6px; margin-bottom: 15px; font-size: 13px; border: 1px solid var(--border-color);">Trạng thái hiện tại: {status_badge}<br><span style="color: var(--text-secondary);">Thông báo: <b>{cay_thue_status["current_task"]}</b></span></div>'

  cay_thue_html = ''
  for ct in cay_thue_services:
    if cay_thue_status['is_ready']:
      btn_cay = f'<a href="/dat-cay-thue/{ct["id"]}" class="btn rgb-btn" style="margin-top: 12px;">⚡ ĐẶT DỊCH VỤ</a>'
    else:
      btn_cay = '<button class="btn" style="background: #475569; cursor: not-allowed; margin-top: 12px;" disabled>Đang bận cày cho khách, vui lòng đợi!</button>'
    delete_ct_btn = f'<div style="position: absolute; top: 15px; right: 15px;"><a href="/admin/delete-cay-thue/{ct["id"]}" class="btn-delete" onclick="return confirm(\'Xóa dịch vụ này?\');">🗑️ XÓA</a></div>' if session.get('role') == 'admin' else ''
    cay_thue_html += f'<div class="card" style="position: relative;">{delete_ct_btn}<div class="product-title">{ct["name"]}</div><p style="color: var(--text-secondary); font-size: 12px;">{ct["desc"]}</p><div class="price">{ct["price"]:,}đ</div>{btn_cay}</div>'
  if not cay_thue_html:
    cay_thue_html = '<p style="color: var(--text-secondary); font-size: 13px;">Chưa có gói cày thuê nào.</p>'

  nap_html = ''
  if 'username' in session and session.get('role') != 'admin':
    curr_username = session['username']
    suggest_note = f'NAP {curr_username.upper()}'
    nap_html = f'''
    <div class="card" style="border: 1px solid var(--success);">
        <h3 class="rgb-text" style="margin-top:0;">🏦 Tạo Mã QR Ngân Hàng</h3>

        <label style="font-size: 13px; color: var(--text-secondary);">Chọn Ngân Hàng</label>
        <select id="bank">
            <option value="MB">MB Bank (Quân Đội)</option>
            <option value="VCB">Vietcombank</option>
            <option value="TCB">Techcombank</option>
            <option value="BIDV">BIDV</option>
            <option value="ICB">VietinBank</option>
            <option value="ACB">ACB</option>
            <option value="TPB">TPBank</option>
            <option value="VPB">VPBank</option>
            <option value="MSB">MSB</option>
            <option value="VIB">VIB</option>
            <option value="SHB">SHB</option>
            <option value="OCB">OCB</option>
            <option value="CAKE">CAKE by VPBank</option>
            <option value="TIMO">Timo</option>
        </select>

        <label style="font-size: 13px; color: var(--text-secondary);">Số Tài Khoản</label>
        <input type="text" id="accNo" placeholder="Nhập số tài khoản nhận tiền">

        <label style="font-size: 13px; color: var(--text-secondary);">Tên Chủ Tài Khoản (Không dấu)</label>
        <input type="text" id="accName" placeholder="VD: NGUYEN VAN TIEN">

        <label style="font-size: 13px; color: var(--text-secondary);">Số Tiền (VNĐ - Có thể bỏ trống)</label>
        <input type="number" id="amount" value="50000" placeholder="VD: 50000">

        <label style="font-size: 13px; color: var(--text-secondary);">Nội Dung Chuyển Khoản</label>
        <input type="text" id="memo" value="{suggest_note}" placeholder="VD: NAP12345">

        <button type="button" onclick="taoMaQR()" style="width:100%; padding:13px; margin-top:14px; background:#00e676; color:#000; font-weight:bold; border:none; border-radius:8px; font-size:15px; cursor:pointer;">
            TẠO MÃ QR NGAY
        </button>

        <div class="qr-box" id="qrBox">
            <img id="qrImage" src="" alt="Mã QR VietQR">
            <div class="qr-details" id="qrDetails"></div>
            <div class="btn-row">
                <button type="button" class="btn-sub btn-copy" onclick="copyLink()">Sao chép link ảnh</button>
                <button type="button" class="btn-sub btn-download" onclick="taiAnhQR()">Tải ảnh QR</button>
            </div>
        </div>

        <form action="/nap-the" method="POST" style="margin-top: 22px; border-top: 1px dashed var(--border-color); padding-top: 18px;">
            <h4 style="color: var(--accent); margin: 0 0 12px 0; font-size: 15px;">Gửi Thẻ Cào (Duyệt Tay)</h4>
            <label style="font-size: 13px; color: var(--text-secondary);">Nhà mạng:</label>
            <select name="telco"><option value="VIETTEL">Viettel</option><option value="MOBIFONE">Mobifone</option><option value="VINAPHONE">Vinaphone</option></select>
            <label style="font-size: 13px; color: var(--text-secondary);">Mệnh giá:</label>
            <select name="amount"><option value="10000">10.000 đ</option><option value="20000">20.000 đ</option><option value="50000">50.000 đ</option><option value="100000">100.000 đ</option><option value="200000">200.000 đ</option><option value="500000">500.000 đ</option></select>
            <input type="text" name="code" placeholder="Mã thẻ cào" required>
            <input type="text" name="serial" placeholder="Số Serial" required>
            <button type="submit" class="btn rgb-btn" style="margin-top: 12px;">GỬI THẺ CÀO DUYỆT</button>
        </form>
    </div>
    '''

  banner_html = '<div class="card" style="text-align: center; padding: 10px; border: 1px solid var(--primary); background: linear-gradient(180deg, rgba(255,71,87,0.05), var(--card-bg));"><img src="https://i.ibb.co/Z1Yck7SH/7475196962448704520-avatar-png.png" alt="Banner" style="width: 100%; max-height: 250px; object-fit: cover; border-radius: 10px;"></div>'

  content = banner_html + nap_html + f'<div style="display: grid; grid-template-columns: 1fr; gap: 20px;"><div><h2 class="rgb-text">🔥 DANH MỤC TÀI KHOẢN</h2><div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px;">{products_html}</div><h2 class="rgb-text" style="margin-top: 30px;">⚔️ DỊCH VỤ CÀY THUÊ UY TÍN</h2>{status_note_box}<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px;">{cay_thue_html}</div></div><div><div class="card" style="border: 1px solid var(--accent); margin-bottom: 20px;"><h3 class="rgb-text" style="text-align: center; margin-top: 0;">🏆 TOP NẠP TIỀN</h3>{top_html}</div>{chat_html}</div></div>'

  js_template = """
  <script>
  const INIT_BANK = "__DEFAULT_BANK__";
  const INIT_ACC_NO = "__DEFAULT_ACC_NO__";
  const INIT_ACC_NAME = "__DEFAULT_ACC_NAME__";

  (function initQrForm() {
      const bankEl = document.getElementById("bank");
      const accNoEl = document.getElementById("accNo");
      const accNameEl = document.getElementById("accName");
      if (!bankEl || !accNoEl || !accNameEl) return;

      bankEl.value = localStorage.getItem("saved_bank") || INIT_BANK || "MB";
      accNoEl.value = localStorage.getItem("saved_accNo") || INIT_ACC_NO || "";
      accNameEl.value = localStorage.getItem("saved_accName") || INIT_ACC_NAME || "";

      if (accNoEl.value.trim()) {
          taoMaQR();
      }
  })();

  let currentQrUrl = "";

  function taoMaQR() {
      const bankEl = document.getElementById("bank");
      const accNoEl = document.getElementById("accNo");
      const accNameEl = document.getElementById("accName");
      const amountEl = document.getElementById("amount");
      const memoEl = document.getElementById("memo");
      if (!bankEl || !accNoEl) return;

      const bank = bankEl.value;
      const accNo = accNoEl.value.trim();
      const accName = (accNameEl ? accNameEl.value.trim().toUpperCase() : "");
      const amount = (amountEl ? amountEl.value.trim() : "");
      const memo = (memoEl ? memoEl.value.trim() : "");

      if (!accNo) {
          alert("Vui lòng nhập Số tài khoản!");
          return;
      }

      localStorage.setItem("saved_bank", bank);
      localStorage.setItem("saved_accNo", accNo);
      localStorage.setItem("saved_accName", accName);

      let url = `https://img.vietqr.io/image/${bank}-${accNo}-compact2.png?`;
      const params = [];
      if (amount) params.push(`amount=${amount}`);
      if (memo) params.push(`addInfo=${encodeURIComponent(memo)}`);
      if (accName) params.push(`accountName=${encodeURIComponent(accName)}`);

      currentQrUrl = url + params.join("&");

      document.getElementById("qrImage").src = currentQrUrl;
      document.getElementById("qrBox").style.display = "block";
      document.getElementById("qrDetails").innerHTML = `
          <div>Ngân hàng: <b>${bank}</b></div>
          <div>STK: <b>${accNo}</b></div>
          ${accName ? `<div>Chủ TK: <b>${accName}</b></div>` : ""}
          ${amount ? `<div>Số tiền: <b style="color:#d32f2f;">${Number(amount).toLocaleString('vi-VN')}đ</b></div>` : ""}
          ${memo ? `<div>Nội dung: <b style="color:#0068ff;">${memo}</b></div>` : ""}
      `;
  }

  function copyLink() {
      if (!currentQrUrl) return;
      if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(currentQrUrl).then(() => {
              alert("Đã sao chép link ảnh QR!");
          }).catch(() => {
              prompt("Sao chép link ảnh QR:", currentQrUrl);
          });
      } else {
          prompt("Sao chép link ảnh QR:", currentQrUrl);
      }
  }

  async function taiAnhQR() {
      if (!currentQrUrl) return;
      try {
          const response = await fetch(currentQrUrl);
          const blob = await response.blob();
          const link = document.createElement("a");
          link.href = URL.createObjectURL(blob);
          link.download = `QR_${document.getElementById("bank").value}_${Date.now()}.png`;
          link.click();
      } catch (e) {
          window.open(currentQrUrl, "_blank");
      }
  }

  function buyProduct(productId, productName, productPrice) {
      if (!confirm("Bạn có chắc chắn muốn mua sản phẩm: " + productName + " với giá " + productPrice.toLocaleString() + "đ không?")) {
          return;
      }
      fetch('/api/buy-product/' + productId, {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({})
      })
      .then(res => res.json())
      .then(data => {
          if (data.success) {
              alert("🎉 Mua thành công! Thông tin tài khoản:\\n\\n" + data.account_info + "\\n\\n(Thông tin đã được lưu vào lịch sử giao dịch)");
              window.location.reload();
          } else {
              alert(data.message);
          }
      })
      .catch(() => {
          alert("Đã xảy ra lỗi kết nối!");
      });
  }
  </script>
  """

  content += (
      js_template
      .replace("__DEFAULT_BANK__", DEFAULT_BANK.replace('"', ''))
      .replace("__DEFAULT_ACC_NO__", DEFAULT_ACC_NO.replace('"', ''))
      .replace("__DEFAULT_ACC_NAME__", DEFAULT_ACC_NAME.replace('"', ''))
  )
  return render_template_string(BASE_HTML, content=content, users=users)


@app.route('/dat-cay-thue/<int:ct_id>', methods=['GET', 'POST'])
def dat_cay_thue(ct_id):
  if 'username' not in session:
    flash('Vui lòng đăng nhập để đặt dịch vụ!')
    return redirect(url_for('login'))
  if not cay_thue_status['is_ready']:
    flash('Shop đang bận, vui lòng đợi!')
    return redirect(url_for('index'))
  service = next((s for s in cay_thue_services if s['id'] == ct_id), None)
  if not service:
    flash('Không tìm thấy gói cày!')
    return redirect(url_for('index'))
  username = session['username']
  if request.method == 'POST':
    username_game = request.form.get('username_game', '').strip()
    password_game = request.form.get('password_game', '').strip()
    if not username_game or not password_game:
      flash('Nhập đủ tài khoản và mật khẩu game!')
    elif users[username]['balance'] < service['price']:
      flash('Số dư không đủ!')
    else:
      users[username]['balance'] -= service['price']
      purchase_history.append({
          'user': username,
          'product_name': f"Cày thuê: {service['name']}",
          'account_details': f"TK: {username_game} | Pass: {password_game}"
      })
      send_telegram_notification(
          f"⚔️ <b>Có đơn cày thuê!</b>\nUser: {username}\nGói: {service['name']}\nTK: {username_game} | Pass: {password_game}"
      )
      flash('Đặt đơn thành công!')
      return redirect(url_for('lich_su'))
  content = f"""
    <div class="card" style="max-width: 500px; margin: auto; border: 1px solid var(--accent);">
        <h2 class="rgb-text" style="text-align: center;">ĐẶT CÀY THUÊ</h2>
        <p style="color: var(--text-secondary); text-align: center;"><b>{service['name']}</b></p>
        <p class="price" style="text-align: center;">Giá: {service['price']:,}đ</p>
        <form method="POST">
            <label style="font-size: 13px; color: var(--text-secondary);">Tài khoản game:</label>
            <input type="text" name="username_game" placeholder="Nhập TK game..." required>
            <label style="font-size: 13px; color: var(--text-secondary);">Mật khẩu game:</label>
            <input type="password" name="password_game" placeholder="Nhập MK game..." required>
            <label style="font-size: 13px; color: var(--text-secondary);">Ghi chú thêm:</label>
            <textarea name="note_game" placeholder="Ghi chú..." rows="3"></textarea>
            <button type="submit" class="btn rgb-btn" style="margin-top: 15px;">XÁC NHẬN ĐẶT ĐƠN</button>
        </form>
        <div style="text-align: center; margin-top: 15px;"><a href="/" style="color: var(--text-secondary); font-size: 13px;">← Quay lại</a></div>
    </div>
    """
  return render_template_string(BASE_HTML, content=content, users=users)


@app.route('/doi-mat-khau', methods=['GET', 'POST'])
def doi_mat_khau():
  if 'username' not in session:
    return redirect(url_for('login'))
  if request.method == 'POST':
    username = session['username']
    old_pass = request.form.get('old_password', '').strip()
    new_pass = request.form.get('new_password', '').strip()
    if users[username]['password'] != old_pass:
      flash('Mật khẩu cũ không đúng!')
    elif len(new_pass) < 3:
      flash('Mật khẩu mới quá ngắn!')
    else:
      users[username]['password'] = new_pass
      flash('Đổi mật khẩu thành công!')
      return redirect(url_for('index'))
  content = """
    <div class="card" style="max-width: 420px; margin: auto;">
        <h2 class="rgb-text" style="text-align: center;">ĐỔI MẬT KHẨU</h2>
        <form method="POST">
            <label style="font-size: 13px; color: var(--text-secondary);">Mật khẩu cũ:</label>
            <input type="password" name="old_password" required>
            <label style="font-size: 13px; color: var(--text-secondary);">Mật khẩu mới:</label>
            <input type="password" name="new_password" required>
            <button type="submit" class="btn rgb-btn" style="margin-top: 15px;">ĐỔI MẬT KHẨU</button>
        </form>
    </div>
    """
  return render_template_string(BASE_HTML, content=content, users=users)


@app.route('/api/buy-product/<int:product_id>', methods=['POST'])
def api_buy_product(product_id):
  if 'username' not in session:
    return jsonify({'success': False, 'message': 'Vui lòng đăng nhập trước khi mua hàng!'})
  username = session['username']
  product = next((p for p in products if p['id'] == product_id), None)
  if not product or len(product.get('game_accs', [])) <= 0:
    return jsonify({'success': False, 'message': 'Sản phẩm này đã hết hàng!'})

  final_price = product['price']
  if users[username]['balance'] < final_price:
    return jsonify({'success': False, 'message': 'Số dư trong tài khoản của bạn không đủ để mua sản phẩm này!'})

  users[username]['balance'] -= final_price
  acc_info = product['game_accs'].pop(0)
  purchase_history.append({'user': username, 'product_name': product['name'], 'account_details': acc_info})
  send_telegram_notification(f"🛒 <b>Mua acc thành công!</b>\nUser: {username}\nSP: {product['name']}\nAcc: {acc_info}")
  return jsonify({'success': True, 'account_info': acc_info})


@app.route('/login', methods=['GET', 'POST'])
def login():
  if request.method == 'POST':
    username = request.form['username']
    password = request.form['password']
    if username in users and users[username]['password'] == password:
      session['username'] = username
      session['role'] = users[username]['role']
      flash('Đăng nhập thành công!')
      return redirect(url_for('index'))
    flash('Sai tài khoản hoặc mật khẩu!')
  content = '<div class="card" style="max-width: 420px; margin: auto; border: 1px solid var(--primary);"><h2 class="rgb-text" style="text-align: center;">ĐĂNG NHẬP</h2><form method="POST"><label style="font-size: 13px; color: var(--text-secondary);">Tài khoản:</label><input type="text" name="username" required><label style="font-size: 13px; color: var(--text-secondary);">Mật khẩu:</label><input type="password" name="password" required><button type="submit" class="btn rgb-btn" style="margin-top: 15px;">ĐĂNG NHẬP</button></form></div>'
  return render_template_string(BASE_HTML, content=content, users=users)


@app.route('/register', methods=['GET', 'POST'])
def register():
  if request.method == 'POST':
    username = request.form['username'].strip()
    password = request.form['password'].strip()
    if not username or not password:
      flash('Nhập đủ thông tin!')
    elif username in users:
      flash('Tài khoản đã tồn tại!')
    else:
      users[username] = {'password': password, 'role': 'user', 'balance': 0, 'total_deposited': 0}
      flash('Đăng ký thành công!')
      return redirect(url_for('login'))
  content = '<div class="card" style="max-width: 420px; margin: auto;"><h2 class="rgb-text" style="text-align: center;">ĐĂNG KÝ</h2><form method="POST"><label style="font-size: 13px; color: var(--text-secondary);">Tài khoản:</label><input type="text" name="username" required><label style="font-size: 13px; color: var(--text-secondary);">Mật khẩu:</label><input type="password" name="password" required><button type="submit" class="btn rgb-btn" style="margin-top: 15px;">ĐĂNG KÝ</button></form></div>'
  return render_template_string(BASE_HTML, content=content, users=users)


@app.route('/logout')
def logout():
  session.clear()
  return redirect(url_for('index'))


@app.route('/admin/delete/<int:product_id>')
def delete_product(product_id):
  if 'username' not in session or session.get('role') != 'admin':
    return redirect(url_for('index'))
  global products
  products = [p for p in products if p['id'] != product_id]
  flash('Đã xóa sản phẩm!')
  return redirect(url_for('index'))


@app.route('/admin/delete-cay-thue/<int:ct_id>')
def delete_cay_thue(ct_id):
  if 'username' not in session or session.get('role') != 'admin':
    return redirect(url_for('index'))
  global cay_thue_services
  cay_thue_services = [s for s in cay_thue_services if s['id'] != ct_id]
  flash('Đã xóa gói cày!')
  return redirect(url_for('admin'))


@app.route('/admin/delete-private-acc/<int:acc_id>')
def delete_private_acc(acc_id):
  if 'username' not in session or session.get('role') != 'admin':
    return redirect(url_for('index'))
  global private_cai_cuoc_db
  private_cai_cuoc_db = [acc for acc in private_cai_cuoc_db if acc['id'] != acc_id]
  flash('Đã xóa ghi chú!')
  return redirect(url_for('admin'))


@app.route('/admin/coupon/toggle/<int:coupon_id>', methods=['POST'])
def toggle_coupon(coupon_id):
  if 'username' not in session or session.get('role') != 'admin':
    return redirect(url_for('index'))
  for c in coupons_db:
    if c['id'] == coupon_id:
      c['is_active'] = not c.get('is_active', True)
      flash('Đã cập nhật trạng thái mã giảm giá!')
      break
  return redirect(url_for('admin'))


@app.route('/nap-the', methods=['POST'])
def nap_the():
  if 'username' not in session:
    return redirect(url_for('login'))
  cards_queue.append({
      'id': len(cards_queue) + 1,
      'user': session['username'],
      'type': request.form['telco'],
      'info': f"Seri: {request.form['serial']}",
      'amount': int(request.form['amount']),
      'status': 'Đang chờ Admin duyệt'
  })
  send_telegram_notification(f"💳 <b>Thẻ cào mới!</b>\nUser: {session['username']}\nTrị giá: {int(request.form['amount']):,}đ")
  flash('Đã gửi thẻ chờ duyệt!')
  return redirect(url_for('index'))


@app.route('/admin/duyet-the/<int:card_id>', methods=['POST'])
def duyet_the(card_id):
  if 'username' not in session or session.get('role') != 'admin':
    return redirect(url_for('index'))
  for c in cards_queue:
    if c['id'] == card_id and c['status'] == 'Đang chờ Admin duyệt':
      c['status'] = 'Thành công'
      users[c['user']]['balance'] += c['amount']
      users[c['user']]['total_deposited'] = users[c['user']].get('total_deposited', 0) + c['amount']
      flash('Đã duyệt thẻ!')
      break
  return redirect(url_for('admin'))


@app.route('/admin/huy-the/<int:card_id>', methods=['POST'])
def huy_the(card_id):
  if 'username' not in session or session.get('role') != 'admin':
    return redirect(url_for('index'))
  for c in cards_queue:
    if c['id'] == card_id:
      c['status'] = 'Đã hủy'
      flash('Đã hủy thẻ!')
      break
  return redirect(url_for('admin'))


@app.route('/lich-su')
def lich_su():
  if 'username' not in session:
    return redirect(url_for('login'))
  user_history = [h for h in purchase_history if h['user'] == session['username']]
  history_html = '<h2 class="rgb-text">📜 LỊCH SỬ GIAO DỊCH</h2>'
  if not user_history:
    history_html += '<div class="card" style="text-align: center; color: var(--text-secondary);"><p>Chưa có lịch sử.</p></div>'
  else:
    for h in user_history:
      history_html += f'<div class="card"><p style="margin: 0 0 5px 0; color: var(--text-secondary);"><b>Sản phẩm:</b> {h["product_name"]}</p><p style="margin: 0;"><b>Chi tiết tài khoản:</b> <span style="color: var(--success); font-weight: 600;">{h["account_details"]}</span></p></div>'
  return render_template_string(BASE_HTML, content=history_html, users=users)


@app.route('/send-message', methods=['POST'])
def send_message():
  if 'username' not in session:
    return redirect(url_for('login'))
  msg = request.form['message'].strip()
  if msg:
    messages_db.append({'user': session['username'], 'sender': session['username'], 'message': msg})
    flash('Đã gửi tin nhắn!')
  return redirect(url_for('index'))


@app.route('/admin', methods=['GET', 'POST'])
def admin():
  if 'username' not in session or session.get('role') != 'admin':
    flash('Không có quyền!')
    return redirect(url_for('index'))

  if request.method == 'POST' and 'add_product' in request.form:
    name = request.form['name']
    price = int(request.form['price'])
    category = request.form['category']
    desc = request.form['desc']
    game_acc = request.form['game_acc'].strip()

    images_list = []
    uploaded_files = request.files.getlist('image_files')
    for file in uploaded_files:
      if file and file.filename:
        filename = datetime.now().strftime('%Y%m%d%H%M%S_') + ''.join(random.choices('0123456789abcdef', k=6)) + '_' + file.filename
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        images_list.append(f'/{filepath}')

    if not images_list:
      images_list = ['https://i.ibb.co/Z1Yck7SH/7475196962448704520-avatar-png.png']

    existing = next((p for p in products if p['name'] == name), None)
    if existing:
      if game_acc:
        existing['game_accs'].append(game_acc)
      flash('Đã thêm acc vào sản phẩm có sẵn!')
    else:
      new_id = products[-1]['id'] + 1 if products else 1000
      products.append({
          'id': new_id,
          'name': name,
          'category': category,
          'desc': desc,
          'price': price,
          'images': images_list,
          'game_accs': [game_acc] if game_acc else [],
      })
      flash('Đã thêm sản phẩm mới thành công!')
    return redirect(url_for('admin'))

  if request.method == 'POST' and 'add_cay_thue' in request.form:
    name = request.form['ct_name'].strip()
    price = int(request.form['ct_price'])
    desc = request.form['ct_desc'].strip()
    if name:
      new_id = cay_thue_services[-1]['id'] + 1 if cay_thue_services else 1
      cay_thue_services.append({'id': new_id, 'name': name, 'price': price, 'desc': desc})
      flash('Đã thêm gói cày thuê!')
    return redirect(url_for('admin'))

  if request.method == 'POST' and 'add_private_acc' in request.form:
    account = request.form.get('private_account', '').strip()
    note = request.form.get('private_note', '').strip()
    if account:
      new_id = private_cai_cuoc_db[-1]['id'] + 1 if private_cai_cuoc_db else 1
      private_cai_cuoc_db.append({'id': new_id, 'account': account, 'note': note})
      flash('Đã lưu sổ tay!')
    return redirect(url_for('admin'))

  if request.method == 'POST' and 'update_cay_thue_status' in request.form:
    ready_val = request.form.get('is_ready')
    cay_thue_status['is_ready'] = True if ready_val == 'on' else False
    cay_thue_status['current_task'] = request.form.get('current_task', '').strip()
    flash('Đã cập nhật trạng thái!')
    return redirect(url_for('admin'))

  if request.method == 'POST' and 'add_coupon' in request.form:
    code = request.form['coupon_code'].strip().upper()
    discount = float(request.form['discount_amount'])
    days = int(request.form.get('expires_in_days', 3))
    max_uses = int(request.form.get('max_uses', 10))
    if code:
      coupons_db.append({
          'id': len(coupons_db) + 1,
          'code': code,
          'discount_amount': discount,
          'expiry_date': datetime.now().timestamp() + (days * 86400),
          'max_uses': max_uses,
          'used_count': 0,
          'is_active': True,
      })
      flash('Đã tạo mã giảm giá!')
    return redirect(url_for('admin'))

  if request.method == 'POST' and 'bonus_user' in request.form:
    target = request.form['target_username'].strip()
    amount = int(request.form['bonus_amount'])
    if target in users:
      users[target]['balance'] += amount
      flash(f'Đã cộng {amount:,}đ cho {target}!')
    return redirect(url_for('admin'))

  if request.method == 'POST' and 'reply_msg' in request.form:
    target_user = request.form['target_user']
    reply_text = request.form['reply_text'].strip()
    if reply_text:
      messages_db.append({'user': target_user, 'sender': 'admin', 'message': reply_text})
      flash('Đã phản hồi khách!')
    return redirect(url_for('admin'))

  private_accs_html = ''.join([f'<div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color); padding: 10px 0; font-size: 13px;"><div><b style="color: var(--success);">🎮 {acc["account"]}</b><br><span style="color: var(--accent);">📝 {acc["note"]}</span></div><a href="/admin/delete-private-acc/{acc["id"]}" class="btn-delete" onclick="return confirm(\'Xóa?\');">🗑️ XÓA</a></div>' for acc in private_cai_cuoc_db]) if private_cai_cuoc_db else '<p style="color: var(--text-secondary); font-size: 13px;">Sổ tay trống.</p>'

  coupons_html = ''
  for c in coupons_db:
    coupons_html += f'<div style="display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-color); padding: 10px 0; font-size: 13px;"><span><b>{c["code"]}</b> (-{c["discount_amount"]:,.0f}đ)</span><form action="/admin/coupon/toggle/{c["id"]}" method="POST" style="margin:0;"><button type="submit" class="rgb-btn" style="padding: 4px 10px; border-radius: 4px; border:none; cursor:pointer;">{"Tắt" if c["is_active"] else "Bật"}</button></form></div>'

  chat_users = sorted(list(set([m['user'] for m in messages_db])))
  chat_admin_html = ''.join([f'<div class="card" style="background: #12131c; margin-bottom: 12px;"><p><b>Khách: <span style="color: #70a1ff;">{cu}</span></b></p><div style="background: #181a25; padding: 10px; border-radius: 8px; max-height: 100px; overflow-y: auto; font-size: 13px; margin-bottom: 10px;">' + ''.join([f"<div><b>{m['sender']}:</b> {m['message']}</div>" for m in messages_db if m['user'] == cu]) + f'</div><form method="POST"><input type="hidden" name="target_user" value="{cu}"><input type="text" name="reply_text" placeholder="Trả lời..." required style="margin: 0 0 8px 0;"><button type="submit" name="reply_msg" class="btn rgb-btn" style="padding: 6px; font-size: 12px;">GỬI</button></form></div>' for cu in chat_users])

  cards_html = ''.join([f'<div class="card"><p><b>User:</b> {c["user"]} | <b>{c["type"]}</b> | <span style="color: var(--accent);">{c["amount"]:,}đ</span></p><p><b>Info:</b> {c["info"]}</p><p><b>Trạng thái:</b> <span style="color: var(--success);">{c["status"]}</span></p>' + (f'<div style="display: flex; gap: 8px; margin-top: 8px;"><form action="/admin/duyet-the/{c["id"]}" method="POST" style="margin:0;"><button type="submit" class="btn rgb-btn" style="background: #2ed573; padding: 6px; font-size: 12px;">✔️ DUYỆT</button></form><form action="/admin/huy-the/{c["id"]}" method="POST" style="margin:0;"><button type="submit" class="btn rgb-btn" style="background: #ff4757; padding: 6px; font-size: 12px;">❌ HỦY</button></form></div>' if c['status'] == 'Đang chờ Admin duyệt' else '') + '</div>' for c in cards_queue]) if cards_queue else '<p style="color: var(--text-secondary); font-size: 13px;">Không có thẻ cào.</p>'

  checked_attr = 'checked' if cay_thue_status['is_ready'] else ''

  admin_content = (
      '<h2 class="rgb-text">⚙️ TRANG QUẢN TRỊ ADMIN</h2>'
      '<div class="card" style="border: 1px solid var(--accent);">'
      '<h3 class="rgb-text" style="margin-top: 0;">📒 Sổ Tay Ghi Chú Cày Cuốc</h3>'
      '<form method="POST">'
      '<input type="text" name="private_account" placeholder="username | password" required>'
      '<textarea name="private_note" placeholder="Ghi chú tiến độ..." rows="2" required></textarea>'
      '<button type="submit" name="add_private_acc" class="btn rgb-btn" style="margin-top: 10px;">LƯU SỔ TAY</button>'
      '</form>'
      '<div style="background: #12131c; padding: 12px; border-radius: 8px; margin-top: 15px; max-height: 200px; overflow-y: auto;">' + private_accs_html + '</div>'
      '</div>'
      '<div class="card" style="border: 1px solid var(--success);">'
      '<h3 class="rgb-text" style="margin-top: 0;">⚡ Trạng Thái Cày Thuê</h3>'
      '<form method="POST">'
      '<div style="display: flex; align-items: center; gap: 10px; margin-bottom: 12px;">'
      f'<input type="checkbox" name="is_ready" {checked_attr} style="width: 20px; height: 20px;">'
      '<label style="font-size: 14px; font-weight: 600; margin: 0;">Sẵn sàng nhận đơn</label></div>'
      f'<input type="text" name="current_task" value="{cay_thue_status["current_task"]}" placeholder="Thông báo trạng thái...">'
      '<button type="submit" name="update_cay_thue_status" class="btn rgb-btn" style="margin-top: 10px;">CẬP NHẬT</button>'
      '</form></div>'
      '<div class="card" style="border: 1px solid var(--primary);">'
      '<h3 class="rgb-text" style="margin-top: 0;">⚔️ Thêm Gói Cày Thuê</h3>'
      '<form method="POST">'
      '<input type="text" name="ct_name" placeholder="Tên gói cày..." required>'
      '<input type="number" name="ct_price" placeholder="Giá tiền (VNĐ)" required>'
      '<input type="text" name="ct_desc" placeholder="Mô tả..." required>'
      '<button type="submit" name="add_cay_thue" class="btn rgb-btn" style="margin-top: 15px;">THÊM GÓI CÀY</button>'
      '</form></div>'
      '<div class="card" style="border: 1px solid var(--primary);">'
      '<h3 class="rgb-text" style="margin-top: 0;">📦 Thêm Sản Phẩm Mới (Chọn Ảnh Từ Điện Thoại)</h3>'
      '<form method="POST" enctype="multipart/form-data">'
      '<label style="font-size: 13px; color: var(--text-secondary);">Tên sản phẩm:</label>'
      '<input type="text" name="name" placeholder="VD: Acc V4..." required>'
      '<label style="font-size: 13px; color: var(--text-secondary);">Phân loại:</label>'
      '<select name="category"><option value="tuichon">Acc Tự Chọn</option><option value="random">Acc Random / Túi Mù</option></select>'
      '<label style="font-size: 13px; color: var(--text-secondary);">Giá tiền (VNĐ):</label>'
      '<input type="number" name="price" placeholder="VD: 30000" required>'
      '<label style="font-size: 13px; color: var(--text-secondary);">Chọn ảnh từ bộ nhớ thiết bị (Có thể chọn nhiều ảnh):</label>'
      '<input type="file" name="image_files" accept="image/*" multiple style="background: #12131c; padding: 10px; border: 1px dashed var(--primary); border-radius: 8px; cursor: pointer; color: white; margin: 10px 0;">'
      '<label style="font-size: 13px; color: var(--text-secondary);">Mô tả ngắn:</label>'
      '<input type="text" name="desc" placeholder="Mô tả..." required>'
      '<label style="font-size: 13px; color: var(--text-secondary);">Tài khoản game:</label>'
      '<input type="text" name="game_acc" placeholder="username | password">'
      '<button type="submit" name="add_product" class="btn rgb-btn" style="margin-top: 15px;">THÊM VÀO KHO</button>'
      '</form></div>'
      '<div class="card" style="border: 1px solid var(--accent);"><h3 class="rgb-text" style="margin-top: 0;">🎟️ Mã Giảm Giá</h3><form method="POST" style="margin-bottom: 15px;"><input type="text" name="coupon_code" placeholder="Mã (VD: GIAM5K)" required><input type="number" name="discount_amount" placeholder="Số tiền giảm (VNĐ)" required><input type="number" name="expires_in_days" placeholder="Số ngày hạn" required><input type="number" name="max_uses" placeholder="Giới hạn lượt dùng" required><button type="submit" name="add_coupon" class="btn rgb-btn" style="margin-top: 8px;">TẠO MÃ</button></form><div style="background: #12131c; padding: 12px; border-radius: 8px;">' + (coupons_html if coupons_html else '<p>Trống.</p>') + '</div></div>'
      '<div class="card" style="border: 1px solid var(--accent);"><h3 class="rgb-text" style="margin-top: 0;">💰 Cộng Tiền User</h3><form method="POST"><input type="text" name="target_username" placeholder="Tên user..." required><input type="number" name="bonus_amount" placeholder="Số tiền..." required><button type="submit" name="bonus_user" class="btn rgb-btn" style="margin-top: 15px;">CỘNG TIỀN</button></form></div>'
      '<div class="card" style="border: 1px solid #70a1ff;"><h3 class="rgb-text" style="margin-top: 0;">💬 Tin Nhắn Khách Hàng</h3>' + (chat_admin_html if chat_admin_html else '<p>Trống.</p>') + '</div>'
      '<div class="card" style="border: 1px solid var(--success);"><h3 class="rgb-text" style="margin-top: 0;">📋 Quản Lý Thẻ Cào</h3>' + cards_html + '</div>'
  )
  return render_template_string(BASE_HTML, content=admin_content, users=users)


if __name__ == '__main__':
  app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
