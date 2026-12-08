from datetime import datetime
import json
import os
import random
import re
import urllib.parse
import urllib.request
from flask import Flask, flash, jsonify, redirect, render_template_string, request, session, url_for

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'tn_gaming_roblox_vip_pro_2026')

UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

TELEGRAM_BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '9230453665:AAE_tHW3wXmCbeQkb3rHPXd51IDK6Wd_y60')
TELEGRAM_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', '8976860826')

# Cấu hình tài khoản nhận VietQR (có thể đặt qua Environment trên Render)
DEFAULT_BANK = os.environ.get('VIETQR_BANK', 'MB')
DEFAULT_ACC_NO = os.environ.get('VIETQR_ACC_NO', '0383549256')
DEFAULT_ACC_NAME = os.environ.get('VIETQR_ACC_NAME', 'NGUYEN VAN TIEN')

# Cấu hình Web API Webhook tự động cộng tiền
WEBHOOK_API_KEY = os.environ.get('BANK_WEBHOOK_API_KEY', 'tn_gaming_webhook_secret_2026')
processed_tx_ids = set()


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


def extract_username_from_content(content: str, known_users: dict):
  """Tách tên user từ nội dung CK dạng 'NAP PLAYER1' hoặc 'NAP_PLAYER1'."""
  if not content:
    return None
  upper_text = content.upper()

  match = re.search(r"\bNAP[_\-\s]*([A-Z0-9_]+)\b", upper_text)
  if match:
    candidate = match.group(1).lower()
    if candidate in known_users:
      return candidate

  for uname in known_users:
    if re.search(rf"\b{re.escape(uname.upper())}\b", upper_text):
      return uname

  return None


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
        'desc': 'Acc max level, full trang bị xịn, haki cực mạnh, giao tự động 24/7',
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
        'desc': 'Cày nhanh gọn, an toàn, bảo mật tuyệt đối, cập nhật tiến độ rõ ràng.'
    }
]

cay_thue_status = {
    'is_ready': True,
    'current_task': 'Đang trống slot, sẵn sàng nhận đơn VIP ngay!'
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
        'message': 'Chào bạn, TN GAMING ROBLOX hỗ trợ gì cho bạn?',
    }
]

BASE_HTML = """
<!DOCTYPE html>
<html lang="vi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>TN GAMING ROBLOX — VIP PRO Shop</title>
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@500;600;700;800&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-void: #07090f;
            --bg-elevated: #0e1320;
            --bg-card: rgba(17, 23, 39, 0.9);
            --bg-input: #090d16;
            --border-subtle: rgba(148, 163, 184, 0.16);
            --border-glow: rgba(56, 189, 248, 0.45);
            --neon-red: #ff3b5c;
            --neon-pink: #ff6b8b;
            --neon-cyan: #22d3ee;
            --neon-blue: #3b82f6;
            --neon-gold: #fbbf24;
            --neon-green: #10b981;
            --text-primary: #f8fafc;
            --text-muted: #94a3b8;
            --grad-vip: linear-gradient(135deg, #ff3b5c 0%, #ff7a18 50%, #fbbf24 100%);
            --grad-cyber: linear-gradient(135deg, #22d3ee 0%, #3b82f6 55%, #8b5cf6 100%);
            --grad-emerald: linear-gradient(135deg, #10b981 0%, #059669 100%);
        }

        * { box-sizing: border-box; }

        html { scroll-behavior: smooth; }

        body {
            background-color: var(--bg-void);
            background-image:
                radial-gradient(circle at 12% 8%, rgba(255, 59, 92, 0.16), transparent 36%),
                radial-gradient(circle at 88% 12%, rgba(34, 211, 238, 0.14), transparent 38%),
                radial-gradient(circle at 50% 95%, rgba(139, 92, 246, 0.12), transparent 45%);
            color: var(--text-primary);
            font-family: 'Plus Jakarta Sans', sans-serif;
            margin: 0;
            padding-bottom: 88px;
            min-height: 100vh;
        }

        h1, h2, h3, h4, .brand-font {
            font-family: 'Outfit', sans-serif;
            letter-spacing: 0.2px;
        }

        .vip-title {
            background: var(--grad-vip);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            font-weight: 800;
        }

        .cyber-title {
            background: var(--grad-cyber);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            font-weight: 800;
        }

        header {
            background: rgba(9, 13, 24, 0.88);
            backdrop-filter: blur(16px);
            -webkit-backdrop-filter: blur(16px);
            border-bottom: 1px solid var(--border-subtle);
            padding: 12px 18px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            position: sticky;
            top: 0;
            z-index: 1000;
            box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
        }

        .logo-area {
            display: flex;
            align-items: center;
            gap: 11px;
            text-decoration: none;
        }

        .logo-ring {
            position: relative;
            width: 42px;
            height: 42px;
            border-radius: 50%;
            padding: 2px;
            background: var(--grad-vip);
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 0 16px rgba(255, 59, 92, 0.45);
        }

        .logo-ring img {
            width: 100%;
            height: 100%;
            border-radius: 50%;
            object-fit: cover;
            background: var(--bg-void);
        }

        .brand-text-wrap {
            display: flex;
            flex-direction: column;
            line-height: 1.1;
        }

        .brand-name {
            font-family: 'Outfit', sans-serif;
            font-weight: 800;
            font-size: 16px;
            background: var(--grad-vip);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
        }

        .brand-sub {
            font-size: 10px;
            font-weight: 700;
            color: var(--neon-cyan);
            letter-spacing: 1.2px;
            text-transform: uppercase;
            margin-top: 2px;
        }

        .header-right {
            display: flex;
            align-items: center;
            gap: 8px;
        }

        .wallet-pill {
            background: rgba(16, 185, 129, 0.14);
            border: 1px solid rgba(16, 185, 129, 0.4);
            color: #6ee7b7;
            padding: 6px 11px;
            border-radius: 999px;
            font-size: 12px;
            font-weight: 700;
            text-decoration: none;
            white-space: nowrap;
        }

        .menu-btn {
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid var(--border-subtle);
            color: var(--text-primary);
            width: 40px;
            height: 40px;
            border-radius: 11px;
            font-size: 19px;
            cursor: pointer;
            display: flex;
            align-items: center;
            justify-content: center;
            transition: all 0.2s ease;
        }

        .menu-btn:hover {
            border-color: var(--neon-cyan);
            box-shadow: 0 0 14px rgba(34, 211, 238, 0.25);
        }

        .drawer-backdrop {
            display: none;
            position: fixed;
            inset: 0;
            background: rgba(2, 6, 23, 0.72);
            backdrop-filter: blur(4px);
            z-index: 1900;
        }

        .drawer-backdrop.show { display: block; }

        .drawer {
            position: fixed;
            top: 0;
            right: -310px;
            width: 300px;
            max-width: 86vw;
            height: 100%;
            background: #0d1220;
            border-left: 1px solid rgba(56, 189, 248, 0.28);
            z-index: 2000;
            transition: right 0.28s cubic-bezier(0.22, 1, 0.36, 1);
            padding: 20px 18px;
            box-shadow: -16px 0 40px rgba(0, 0, 0, 0.65);
            overflow-y: auto;
        }

        .drawer.open { right: 0; }

        .drawer-top {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-bottom: 14px;
            margin-bottom: 14px;
            border-bottom: 1px solid var(--border-subtle);
        }

        .drawer-close {
            background: rgba(255, 59, 92, 0.14);
            border: 1px solid rgba(255, 59, 92, 0.35);
            color: #fda4af;
            width: 34px;
            height: 34px;
            border-radius: 9px;
            font-size: 16px;
            cursor: pointer;
        }

        .drawer a {
            display: flex;
            align-items: center;
            gap: 10px;
            padding: 12px 14px;
            color: var(--text-primary);
            text-decoration: none;
            font-weight: 600;
            border-radius: 11px;
            margin-bottom: 9px;
            background: rgba(30, 41, 59, 0.65);
            border: 1px solid var(--border-subtle);
            font-size: 13.5px;
            transition: all 0.2s ease;
        }

        .drawer a:hover {
            border-color: var(--neon-cyan);
            background: rgba(56, 189, 248, 0.12);
            transform: translateX(-2px);
        }

        .top-wrap {
            max-width: 1140px;
            margin: 14px auto 0 auto;
            padding: 0 14px;
        }

        .notice-banner {
            background: linear-gradient(125deg, rgba(255, 59, 92, 0.14), rgba(15, 23, 42, 0.92) 45%, rgba(34, 211, 238, 0.12));
            border: 1px solid rgba(251, 191, 36, 0.32);
            padding: 14px 16px;
            border-radius: 16px;
            font-size: 13px;
            line-height: 1.58;
            color: #e2e8f0;
            box-shadow: 0 10px 28px rgba(0, 0, 0, 0.35);
        }

        .notice-badge {
            display: inline-block;
            background: rgba(251, 191, 36, 0.18);
            color: var(--neon-gold);
            border: 1px solid rgba(251, 191, 36, 0.4);
            font-size: 11px;
            font-weight: 800;
            padding: 2px 9px;
            border-radius: 999px;
            margin-bottom: 6px;
            text-transform: uppercase;
            letter-spacing: 0.6px;
        }

        .social-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 11px;
            margin-top: 12px;
        }

        .social-item {
            background: rgba(17, 23, 39, 0.88);
            border: 1px solid var(--border-subtle);
            border-radius: 14px;
            padding: 12px 14px;
            text-decoration: none;
            color: var(--text-primary);
            font-size: 13px;
            font-weight: 700;
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            transition: all 0.22s ease;
        }

        .social-item:hover {
            border-color: var(--neon-cyan);
            transform: translateY(-2px);
            box-shadow: 0 10px 24px rgba(34, 211, 238, 0.14);
        }

        .social-left {
            display: flex;
            align-items: center;
            gap: 10px;
        }

        .social-item img {
            width: 32px;
            height: 32px;
            border-radius: 9px;
            object-fit: cover;
        }

        .social-arrow {
            color: var(--text-muted);
            font-size: 14px;
        }

        .container {
            padding: 14px;
            max-width: 1140px;
            margin: auto;
        }

        .card {
            background: var(--bg-card);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid var(--border-subtle);
            border-radius: 18px;
            padding: 18px;
            margin-bottom: 16px;
            box-shadow: 0 14px 32px rgba(0, 0, 0, 0.38);
            position: relative;
            transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
        }

        .card:hover {
            border-color: rgba(56, 189, 248, 0.35);
        }

        .section-head {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 10px;
            margin: 24px 0 14px 0;
        }

        .section-head h2 {
            margin: 0;
            font-size: 20px;
        }

        .section-tag {
            font-size: 11px;
            font-weight: 700;
            color: var(--neon-cyan);
            background: rgba(34, 211, 238, 0.1);
            border: 1px solid rgba(34, 211, 238, 0.28);
            padding: 4px 10px;
            border-radius: 999px;
            white-space: nowrap;
        }

        .catalog-grid {
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 12px;
        }

        @media (min-width: 820px) {
            .catalog-grid {
                grid-template-columns: repeat(3, 1fr);
                gap: 16px;
            }
            .main-split {
                display: grid;
                grid-template-columns: 1.55fr 1fr;
                gap: 20px;
                align-items: start;
            }
        }

        .product-card {
            margin-bottom: 0;
            display: flex;
            flex-direction: column;
            justify-content: space-between;
            overflow: hidden;
        }

        .product-card:hover {
            transform: translateY(-3px);
            box-shadow: 0 18px 36px rgba(0, 0, 0, 0.5);
        }

        .thumb-wrap {
            position: relative;
            border-radius: 13px;
            overflow: hidden;
            margin-bottom: 10px;
            border: 1px solid var(--border-subtle);
            cursor: pointer;
        }

        .thumb-wrap img {
            width: 100%;
            height: 136px;
            object-fit: cover;
            display: block;
            transition: transform 0.3s ease;
        }

        .thumb-wrap:hover img {
            transform: scale(1.04);
        }

        .thumb-badge {
            position: absolute;
            bottom: 8px;
            right: 8px;
            background: rgba(7, 9, 15, 0.82);
            border: 1px solid rgba(255, 255, 255, 0.16);
            color: #f8fafc;
            font-size: 10px;
            font-weight: 700;
            padding: 3px 8px;
            border-radius: 999px;
        }

        .code-pill {
            display: inline-block;
            font-size: 11px;
            font-weight: 700;
            color: var(--neon-cyan);
            background: rgba(34, 211, 238, 0.1);
            padding: 2px 8px;
            border-radius: 6px;
            margin-bottom: 6px;
        }

        .product-title {
            color: var(--text-primary);
            font-weight: 700;
            font-size: 14.5px;
            line-height: 1.38;
            margin-bottom: 6px;
        }

        .product-desc {
            color: var(--text-muted);
            font-size: 12px;
            line-height: 1.48;
            margin: 0 0 10px 0;
        }

        .meta-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding-top: 8px;
            border-top: 1px dashed rgba(148, 163, 184, 0.18);
            margin-bottom: 10px;
        }

        .stock-tag {
            font-size: 12px;
            color: var(--text-muted);
        }

        .stock-tag b {
            color: #e2e8f0;
        }

        .price {
            background: var(--grad-vip);
            -webkit-background-clip: text;
            background-clip: text;
            color: transparent;
            font-family: 'Outfit', sans-serif;
            font-size: 18px;
            font-weight: 800;
        }

        .btn {
            background: var(--grad-vip);
            color: #ffffff;
            border: none;
            padding: 11px 14px;
            width: 100%;
            border-radius: 11px;
            font-family: 'Outfit', sans-serif;
            font-weight: 700;
            font-size: 14px;
            letter-spacing: 0.4px;
            cursor: pointer;
            text-align: center;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            gap: 6px;
            text-decoration: none;
            box-shadow: 0 6px 18px rgba(255, 59, 92, 0.28);
            transition: all 0.2s ease;
        }

        .btn:hover {
            filter: brightness(1.08);
            transform: translateY(-1px);
        }

        .btn-cyber {
            background: var(--grad-cyber);
            box-shadow: 0 6px 18px rgba(59, 130, 246, 0.28);
        }

        .btn-emerald {
            background: var(--grad-emerald);
            box-shadow: 0 6px 18px rgba(16, 185, 129, 0.28);
        }

        .btn-delete {
            background: rgba(255, 59, 92, 0.18);
            border: 1px solid rgba(255, 59, 92, 0.45);
            color: #fda4af;
            padding: 5px 10px;
            border-radius: 8px;
            font-size: 11px;
            font-weight: 700;
            text-decoration: none;
            display: inline-flex;
            align-items: center;
            gap: 4px;
            z-index: 5;
        }

        label.field-label {
            display: block;
            font-size: 12.5px;
            font-weight: 600;
            color: var(--text-muted);
            margin-top: 10px;
        }

        input, select, textarea {
            width: 100%;
            padding: 12px 14px;
            margin: 6px 0 10px 0;
            background: var(--bg-input);
            border: 1px solid var(--border-subtle);
            color: var(--text-primary);
            border-radius: 11px;
            font-family: 'Plus Jakarta Sans', sans-serif;
            font-size: 14px;
            transition: border-color 0.2s ease, box-shadow 0.2s ease;
        }

        input:focus, select:focus, textarea:focus {
            outline: none;
            border-color: var(--neon-cyan);
            box-shadow: 0 0 0 3px rgba(34, 211, 238, 0.15);
        }

        .alert {
            background: rgba(255, 59, 92, 0.14);
            border: 1px solid rgba(255, 59, 92, 0.45);
            color: #fecdd3;
            padding: 12px 16px;
            border-radius: 13px;
            margin-bottom: 16px;
            text-align: center;
            font-weight: 600;
            font-size: 13.5px;
        }

        .status-banner {
            background: rgba(9, 13, 22, 0.88);
            padding: 12px 14px;
            border-radius: 13px;
            margin-bottom: 14px;
            font-size: 13px;
            line-height: 1.55;
            border: 1px solid var(--border-subtle);
        }

        .top-user-item {
            display: flex;
            justify-content: space-between;
            padding: 10px 4px;
            border-bottom: 1px solid rgba(148, 163, 184, 0.12);
            font-size: 13.5px;
            align-items: center;
        }

        .top-user-item:last-child { border-bottom: none; }

        .chat-box {
            background: var(--bg-input);
            border: 1px solid var(--border-subtle);
            border-radius: 12px;
            padding: 12px;
            max-height: 220px;
            overflow-y: auto;
            margin-bottom: 12px;
        }

        .chat-msg {
            margin-bottom: 9px;
            font-size: 13px;
            line-height: 1.45;
            padding: 8px 11px;
            border-radius: 10px;
        }

        .chat-msg.user {
            background: rgba(59, 130, 246, 0.15);
            border: 1px solid rgba(59, 130, 246, 0.3);
            color: #93c5fd;
            text-align: right;
        }

        .chat-msg.admin {
            background: rgba(16, 185, 129, 0.14);
            border: 1px solid rgba(16, 185, 129, 0.3);
            color: #6ee7b7;
            text-align: left;
        }

        .bank-locked-box {
            background: linear-gradient(135deg, rgba(16, 185, 129, 0.12), rgba(34, 211, 238, 0.08));
            border: 1px solid rgba(16, 185, 129, 0.32);
            padding: 12px 14px;
            border-radius: 12px;
            font-size: 13px;
            line-height: 1.7;
            margin-bottom: 10px;
        }

        .quick-amounts {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 8px;
            margin: 6px 0 12px 0;
        }

        .amt-chip {
            background: rgba(30, 41, 59, 0.85);
            border: 1px solid var(--border-subtle);
            color: #e2e8f0;
            padding: 7px 6px;
            border-radius: 9px;
            font-size: 12px;
            font-weight: 700;
            cursor: pointer;
            transition: all 0.18s ease;
        }

        .amt-chip:hover {
            border-color: var(--neon-gold);
            color: var(--neon-gold);
        }

        .qr-box {
            display: none;
            margin-top: 16px;
            text-align: center;
            background: #ffffff;
            color: #0f172a;
            padding: 18px 16px;
            border-radius: 16px;
            box-shadow: 0 14px 34px rgba(0, 0, 0, 0.45);
        }

        .qr-brand {
            font-family: 'Outfit', sans-serif;
            font-weight: 800;
            font-size: 20px;
            color: #dc2626;
            margin-bottom: 8px;
            letter-spacing: 0.8px;
        }

        .qr-box img {
            width: 100%;
            max-width: 265px;
            border-radius: 10px;
            display: block;
            margin: 0 auto;
        }

        .qr-details {
            text-align: left;
            font-size: 13px;
            margin-top: 12px;
            background: #f1f5f9;
            padding: 11px 13px;
            border-radius: 11px;
            line-height: 1.65;
        }

        .btn-row {
            display: flex;
            gap: 10px;
            margin-top: 12px;
        }

        .btn-sub {
            flex: 1;
            padding: 10px 12px;
            border: none;
            border-radius: 10px;
            font-weight: 700;
            cursor: pointer;
            font-size: 13px;
        }

        .btn-download { background: #2563eb; color: #ffffff; }
        .btn-copy { background: #1e293b; color: #ffffff; }

        .modal {
            display: none;
            position: fixed;
            z-index: 3000;
            inset: 0;
            background-color: rgba(2, 6, 23, 0.86);
            backdrop-filter: blur(5px);
            justify-content: center;
            align-items: center;
        }

        .modal-content {
            background: #101626;
            padding: 20px;
            border-radius: 18px;
            border: 1px solid rgba(56, 189, 248, 0.35);
            max-width: 500px;
            width: 92%;
            text-align: center;
            position: relative;
            max-height: 85vh;
            display: flex;
            flex-direction: column;
            box-shadow: 0 24px 50px rgba(0, 0, 0, 0.65);
        }

        .close-modal {
            position: absolute;
            top: 12px;
            right: 14px;
            font-size: 22px;
            color: #e2e8f0;
            cursor: pointer;
            background: rgba(255, 255, 255, 0.08);
            width: 34px;
            height: 34px;
            border-radius: 9px;
            border: none;
        }

        .modal-body {
            overflow-y: auto;
            margin-top: 12px;
            display: flex;
            flex-direction: column;
            gap: 12px;
        }

        .modal-body img {
            width: 100%;
            max-height: 340px;
            object-fit: contain;
            border-radius: 10px;
            border: 1px solid var(--border-subtle);
            background: var(--bg-void);
        }

        .bottom-nav {
            position: fixed;
            bottom: 10px;
            left: 50%;
            transform: translateX(-50%);
            width: calc(100% - 24px);
            max-width: 520px;
            background: rgba(13, 18, 32, 0.92);
            backdrop-filter: blur(16px);
            border: 1px solid rgba(56, 189, 248, 0.28);
            border-radius: 18px;
            display: flex;
            justify-content: space-around;
            padding: 8px 10px;
            z-index: 1000;
            box-shadow: 0 14px 34px rgba(0, 0, 0, 0.6);
        }

        .bottom-item {
            color: var(--text-muted);
            text-decoration: none;
            font-size: 11px;
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 3px;
            font-weight: 700;
            padding: 4px 10px;
            border-radius: 12px;
            transition: all 0.2s ease;
        }

        .bottom-item.active, .bottom-item:hover {
            color: var(--neon-cyan);
            background: rgba(34, 211, 238, 0.08);
        }
    </style>
</head>
<body>
    <header>
        <a href="/" class="logo-area">
            <div class="logo-ring">
                <img src="https://i.ibb.co/Z1Yck7SH/7475196962448704520-avatar-png.png" alt="TN Gaming Logo">
            </div>
            <div class="brand-text-wrap">
                <span class="brand-name">TN GAMING ROBLOX</span>
                <span class="brand-sub">VIP PRO AUTO SHOP</span>
            </div>
        </a>
        <div class="header-right">
            {% if 'username' in session and session['username'] in users %}
                <a href="/lich-su" class="wallet-pill">💎 {{ "{:,.0f}".format(users[session['username']]['balance']) }}đ</a>
            {% endif %}
            <button class="menu-btn" onclick="toggleDrawer()" aria-label="Menu">☰</button>
        </div>
    </header>

    <div class="drawer-backdrop" id="drawerBackdrop" onclick="toggleDrawer()"></div>
    <div class="drawer" id="mobileDrawer">
        <div class="drawer-top">
            <div>
                <div class="brand-name" style="font-size:15px;">TN GAMING MENU</div>
                <div style="font-size:11px; color:var(--text-muted);">Hệ thống điều hướng VIP</div>
            </div>
            <button class="drawer-close" onclick="toggleDrawer()">✕</button>
        </div>
        {% if 'username' in session and session['username'] in users %}
            <a href="#" style="background: rgba(16, 185, 129, 0.15); border-color: rgba(16, 185, 129, 0.4); color: #6ee7b7;">
                💰 Số dư: {{ "{:,.0f}".format(users[session['username']]['balance']) }}đ
            </a>
            <a href="/">🏠 Trang chủ Shop</a>
            <a href="/lich-su">📜 Lịch sử giao dịch</a>
            <a href="/doi-mat-khau">🔒 Đổi mật khẩu</a>
            {% if session.get('role') == 'admin' %}
                <a href="/admin" style="border-color: rgba(251, 191, 36, 0.45); color: var(--neon-gold);">⚙️ Trang Quản Trị Admin</a>
            {% endif %}
            <a href="/logout" style="background: rgba(239, 68, 68, 0.18); border-color: rgba(239, 68, 68, 0.4); color: #fca5a5;">🚪 Đăng xuất</a>
        {% else %}
            <a href="/login">🔑 Đăng nhập hệ thống</a>
            <a href="/register">📝 Đăng ký tài khoản mới</a>
        {% endif %}
    </div>

    <div class="top-wrap">
        <div class="notice-banner">
            <span class="notice-badge">⚡ Thông báo VIP Pro</span><br>
            <b>100% ACC TN GAMING ROBLOX ĐỀU LÀ ROBLOX QUỐC TẾ.</b><br>
            Khi đăng nhập tài khoản Roblox, hệ thống có thể yêu cầu xác minh 2 bước (2FA). Hãy tạo sẵn mã Backup Code để nhận acc tự động nhanh gọn nhất!
        </div>

        <div class="social-grid">
            <a href="https://www.tiktok.com/@idollatao" target="_blank" class="social-item">
                <div class="social-left">
                    <img src="https://sf16-scmcdn-va.ibytedtos.com/obj/eden-va/uv_ln7wvj/ljhwZthlaukjlkulzlp/tiktok-icon-2.png" alt="TikTok">
                    <span>TikTok @idollatao</span>
                </div>
                <span class="social-arrow">↗</span>
            </a>
            <a href="https://t.me/tngaming1" target="_blank" class="social-item">
                <div class="social-left">
                    <img src="https://upload.wikimedia.org/wikipedia/commons/8/82/Telegram_logo.svg" alt="Telegram">
                    <span>Telegram t.me/tngaming1</span>
                </div>
                <span class="social-arrow">↗</span>
            </a>
        </div>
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

    <div id="imageModal" class="modal" onclick="if(event.target === this) closeImageModal()">
        <div class="modal-content">
            <button class="close-modal" onclick="closeImageModal()">×</button>
            <h3 id="modalTitle" class="vip-title" style="margin:0; font-size:16px; padding-right:34px;">Tất Cả Ảnh Sản Phẩm</h3>
            <div class="modal-body" id="modalImagesContainer"></div>
        </div>
    </div>

    <nav class="bottom-nav">
        <a href="/" class="bottom-item active">
            <span>🏠</span>
            <span>Trang chủ</span>
        </a>
        <a href="/lich-su" class="bottom-item">
            <span>📜</span>
            <span>Lịch sử</span>
        </a>
        {% if session.get('role') == 'admin' %}
            <a href="/admin" class="bottom-item">
                <span>⚙️</span>
                <span>Admin</span>
            </a>
        {% elif 'username' in session %}
            <a href="/doi-mat-khau" class="bottom-item">
                <span>🔒</span>
                <span>Tài khoản</span>
            </a>
        {% else %}
            <a href="/login" class="bottom-item">
                <span>🔑</span>
                <span>Đăng nhập</span>
            </a>
        {% endif %}
    </nav>

    <script>
        function toggleDrawer() {
            const drawer = document.getElementById('mobileDrawer');
            const backdrop = document.getElementById('drawerBackdrop');
            drawer.classList.toggle('open');
            backdrop.classList.toggle('show');
        }
        function openImageModal(imagesListJson, title) {
            document.getElementById('modalTitle').innerText = title;
            const container = document.getElementById('modalImagesContainer');
            container.innerHTML = "";
            try {
                const images = JSON.parse(imagesListJson);
                if (images && images.length > 0) {
                    images.forEach((imgUrl) => {
                        const imgElem = document.createElement('img');
                        imgElem.src = imgUrl;
                        container.appendChild(imgElem);
                    });
                } else {
                    container.innerHTML = "<p style='color: var(--text-muted);'>Không có ảnh nào.</p>";
                }
            } catch (e) {
                container.innerHTML = "<p style='color: var(--neon-red);'>Lỗi tải danh sách ảnh.</p>";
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
      top_html += f'<div class="top-user-item"><span><b>{medal}</b> {uname}</span><span style="color: var(--neon-gold); font-weight: 700;">{udata.get("total_deposited", 0):,}đ</span></div>'
      rank += 1
  if not top_html:
    top_html = '<p style="color: var(--text-muted); text-align: center; font-size: 13px; margin:8px 0;">Chưa có dữ liệu nạp tiền.</p>'

  chat_html = ''
  if 'username' in session and session.get('role') != 'admin':
    curr_user = session['username']
    user_msgs = [m for m in messages_db if m['user'] == curr_user]
    msgs_render = ''
    if not user_msgs:
      msgs_render = '<p style="color: var(--text-muted); font-size: 12px; text-align: center; margin:8px 0;">Chưa có tin nhắn, nhắn ngay cho Admin TN GAMING nếu cần hỗ trợ!</p>'
    else:
      for m in user_msgs:
        sender_label = 'Bạn' if m['sender'] == curr_user else 'Admin TN'
        css_class = 'user' if m['sender'] == curr_user else 'admin'
        msgs_render += f'<div class="chat-msg {css_class}"><b>{sender_label}:</b> {m["message"]}</div>'
    chat_html = f'''
    <div class="card" style="border-color: rgba(34, 211, 238, 0.35);">
        <h3 class="cyber-title" style="margin:0 0 10px 0; font-size:17px;">💬 Hỗ Trợ Trực Tuyến</h3>
        <div class="chat-box">{msgs_render}</div>
        <form action="/send-message" method="POST" style="margin:0;">
            <input type="text" name="message" placeholder="Nhập tin nhắn cho Admin..." required style="margin: 0 0 10px 0;">
            <button type="submit" class="btn btn-cyber">GỬI TIN NHẮN</button>
        </form>
    </div>
    '''

  products_html = ''
  for p in products:
    stock_count = len(p.get('game_accs', []))
    pid = p['id']
    pname = p.get('name', '')
    pprice = p.get('price', 0)
    pdesc = p.get('desc', '')

    action_btn = f'<button onclick="buyProduct({pid}, \'{pname}\', {pprice})" class="btn">🛒 MUA NGAY</button>'

    images_list = p.get('images', [])
    if not isinstance(images_list, list) or len(images_list) == 0 or not images_list[0]:
      images_list = ['https://i.ibb.co/Z1Yck7SH/7475196962448704520-avatar-png.png']

    thumb_img = images_list[0]
    images_json_str = json.dumps(images_list).replace('"', '&quot;')
    img_count_label = f"📷 {len(images_list)} ảnh"

    img_tag = f'''
    <div class="thumb-wrap" onclick="openImageModal('{images_json_str}', '{pname}')" title="Bấm để xem tất cả ảnh">
        <img src="{thumb_img}" alt="{pname}">
        <span class="thumb-badge">{img_count_label}</span>
    </div>
    '''
    delete_btn = f'<div style="position: absolute; top: 12px; left: 12px;"><a href="/admin/delete/{pid}" class="btn-delete" onclick="return confirm(\'Xóa sản phẩm này?\');">🗑️ XÓA</a></div>' if session.get('role') == 'admin' else ''

    products_html += f'''
    <div class="card product-card">
        {delete_btn}
        <div>
            {img_tag}
            <span class="code-pill">MÃ #{pid}</span>
            <div class="product-title">{pname}</div>
            <p class="product-desc">{pdesc}</p>
        </div>
        <div>
            <div class="meta-row">
                <span class="stock-tag">Kho: <b>{stock_count}</b></span>
                <span class="price">{pprice:,}đ</span>
            </div>
            {action_btn}
        </div>
    </div>
    '''

  status_badge = '<span style="color: #34d399; font-weight: 800;">🟢 Đang sẵn sàng nhận đơn</span>' if cay_thue_status['is_ready'] else '<span style="color: #fb7185; font-weight: 800;">🔴 Đang bận (Vui lòng đợi)</span>'
  status_note_box = f'''
  <div class="status-banner">
      <div>Trạng thái cày thuê: {status_badge}</div>
      <div style="color: var(--text-muted); margin-top:4px;">Thông báo: <b style="color:#f8fafc;">{cay_thue_status["current_task"]}</b></div>
  </div>
  '''

  cay_thue_html = ''
  for ct in cay_thue_services:
    if cay_thue_status['is_ready']:
      btn_cay = f'<a href="/dat-cay-thue/{ct["id"]}" class="btn btn-cyber">⚡ ĐẶT DỊCH VỤ</a>'
    else:
      btn_cay = '<button class="btn" style="background: #334155; box-shadow:none; cursor: not-allowed;" disabled>Đang bận cày cho khách</button>'
    delete_ct_btn = f'<div style="position: absolute; top: 12px; right: 12px;"><a href="/admin/delete-cay-thue/{ct["id"]}" class="btn-delete" onclick="return confirm(\'Xóa dịch vụ này?\');">🗑️ XÓA</a></div>' if session.get('role') == 'admin' else ''
    cay_thue_html += f'''
    <div class="card product-card">
        {delete_ct_btn}
        <div>
            <span class="code-pill">DỊCH VỤ #{ct["id"]}</span>
            <div class="product-title">{ct["name"]}</div>
            <p class="product-desc">{ct["desc"]}</p>
        </div>
        <div>
            <div class="meta-row">
                <span class="stock-tag">Uy tín: <b>VIP</b></span>
                <span class="price">{ct["price"]:,}đ</span>
            </div>
            {btn_cay}
        </div>
    </div>
    '''
  if not cay_thue_html:
    cay_thue_html = '<p style="color: var(--text-muted); font-size: 13px;">Chưa có gói cày thuê nào.</p>'

  nap_html = ''
  if 'username' in session and session.get('role') != 'admin':
    curr_username = session['username']
    suggest_note = f'NAP {curr_username.upper()}'
    qr_bank = DEFAULT_BANK or 'MB'
    qr_stk = DEFAULT_ACC_NO or '0383549256'
    qr_name = DEFAULT_ACC_NAME or 'NGUYEN VAN TIEN'
    nap_html = f'''
    <div class="card" style="border-color: rgba(16, 185, 129, 0.38);">
        <h3 class="vip-title" style="margin:0 0 10px 0; font-size:18px;">🏦 NẠP TIỀN VIETQR SIÊU TỐC</h3>

        <div class="bank-locked-box">
            <div>Ngân hàng: <b style="color:var(--neon-gold);">{qr_bank}</b></div>
            <div>Số tài khoản: <b style="color:#34d399;">{qr_stk}</b></div>
            <div>Chủ tài khoản: <b>{qr_name}</b></div>
        </div>

        <input type="hidden" id="bank" value="{qr_bank}">
        <input type="hidden" id="accNo" value="{qr_stk}">
        <input type="hidden" id="accName" value="{qr_name}">

        <label class="field-label">Số Tiền Muốn Nạp (VNĐ)</label>
        <input type="number" id="amount" value="50000" min="1000" step="1000" placeholder="VD: 50000">

        <div class="quick-amounts">
            <button type="button" class="amt-chip" onclick="setQrAmount(20000)">20.000đ</button>
            <button type="button" class="amt-chip" onclick="setQrAmount(50000)">50.000đ</button>
            <button type="button" class="amt-chip" onclick="setQrAmount(100000)">100.000đ</button>
            <button type="button" class="amt-chip" onclick="setQrAmount(200000)">200.000đ</button>
        </div>

        <label class="field-label">Nội Dung Chuyển Khoản</label>
        <input type="text" id="memo" value="{suggest_note}" placeholder="VD: {suggest_note}">

        <button type="button" onclick="taoMaQR()" class="btn btn-emerald" style="margin-top:6px;">
            TẠO MÃ QR NGAY
        </button>

        <div class="qr-box" id="qrBox">
            <div class="qr-brand">VIETQR • TN GAMING</div>
            <img id="qrImage" src="" alt="Mã QR VietQR">
            <div class="qr-details" id="qrDetails"></div>
            <div class="btn-row">
                <button type="button" class="btn-sub btn-copy" onclick="copyLink()">Sao chép link ảnh</button>
                <button type="button" class="btn-sub btn-download" onclick="taiAnhQR()">Tải ảnh QR</button>
            </div>
        </div>

        <form action="/nap-the" method="POST" style="margin-top: 22px; border-top: 1px dashed rgba(148, 163, 184, 0.22); padding-top: 16px;">
            <h4 style="color: var(--neon-gold); margin: 0 0 8px 0; font-size: 15px;">💳 Gửi Thẻ Cào (Duyệt Tay)</h4>
            <label class="field-label">Nhà mạng:</label>
            <select name="telco">
                <option value="VIETTEL">Viettel</option>
                <option value="MOBIFONE">Mobifone</option>
                <option value="VINAPHONE">Vinaphone</option>
            </select>
            <label class="field-label">Mệnh giá:</label>
            <select name="amount">
                <option value="10000">10.000 đ</option>
                <option value="20000">20.000 đ</option>
                <option value="50000">50.000 đ</option>
                <option value="100000">100.000 đ</option>
                <option value="200000">200.000 đ</option>
                <option value="500000">500.000 đ</option>
            </select>
            <input type="text" name="code" placeholder="Mã thẻ cào" required>
            <input type="text" name="serial" placeholder="Số Serial" required>
            <button type="submit" class="btn" style="margin-top: 6px;">GỬI THẺ CÀO DUYỆT</button>
        </form>
    </div>
    '''

  banner_html = '''
  <div class="card" style="padding:10px; border-color: rgba(255, 59, 92, 0.35); overflow:hidden;">
      <img src="https://i.ibb.co/Z1Yck7SH/7475196962448704520-avatar-png.png" alt="TN Gaming Roblox Banner" style="width:100%; max-height:250px; object-fit:cover; border-radius:13px; display:block;">
  </div>
  '''

  content = (
      banner_html
      + nap_html
      + f'''
      <div class="main-split">
          <div>
              <div class="section-head">
                  <h2 class="vip-title">🔥 DANH MỤC TÀI KHOẢN</h2>
                  <span class="section-tag">AUTO 24/7</span>
              </div>
              <div class="catalog-grid">{products_html}</div>

              <div class="section-head" style="margin-top:28px;">
                  <h2 class="cyber-title">⚔️ DỊCH VỤ CÀY THUÊ VIP</h2>
                  <span class="section-tag">AN TOÀN</span>
              </div>
              {status_note_box}
              <div class="catalog-grid">{cay_thue_html}</div>
          </div>

          <div>
              <div class="card" style="border-color: rgba(251, 191, 36, 0.38);">
                  <h3 class="vip-title" style="text-align:center; margin:0 0 12px 0; font-size:18px;">🏆 TOP NẠP TIỀN</h3>
                  {top_html}
              </div>
              {chat_html}
          </div>
      </div>
      '''
  )

  js_template = """
  <script>
  let currentQrUrl = "";

  (function initQrForm() {
      const accNoEl = document.getElementById("accNo");
      if (accNoEl && accNoEl.value.trim()) {
          taoMaQR();
      }
  })();

  function setQrAmount(val) {
      const amountEl = document.getElementById("amount");
      if (amountEl) {
          amountEl.value = val;
          taoMaQR();
      }
  }

  function taoMaQR() {
      const bankEl = document.getElementById("bank");
      const accNoEl = document.getElementById("accNo");
      const accNameEl = document.getElementById("accName");
      const amountEl = document.getElementById("amount");
      const memoEl = document.getElementById("memo");
      if (!bankEl || !accNoEl) return;

      const bank = bankEl.value.trim();
      const accNo = accNoEl.value.trim();
      const accName = (accNameEl ? accNameEl.value.trim().toUpperCase() : "");
      const amount = (amountEl ? amountEl.value.trim() : "");
      const memo = (memoEl ? memoEl.value.trim() : "");

      if (!accNo) {
          alert("Chưa cấu hình Số tài khoản!");
          return;
      }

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
          ${amount ? `<div>Số tiền: <b style="color:#dc2626;">${Number(amount).toLocaleString('vi-VN')}đ</b></div>` : ""}
          ${memo ? `<div>Nội dung: <b style="color:#2563eb;">${memo}</b></div>` : ""}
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

  content += js_template
  return render_template_string(BASE_HTML, content=content, users=users)


@app.route('/api/webhook/bank-topup', methods=['POST'])
def webhook_bank_topup():
  auth_header = request.headers.get('Authorization', '')
  expected_token = f"Apikey {WEBHOOK_API_KEY}"
  query_key = request.args.get('api_key', '')

  if auth_header != expected_token and query_key != WEBHOOK_API_KEY:
    return jsonify({'success': False, 'message': 'Unauthorized'}), 401

  data = request.get_json(silent=True) or {}

  tx_id = str(
      data.get('id')
      or data.get('transaction_id')
      or data.get('referenceCode')
      or ''
  ).strip()
  transfer_type = str(data.get('transferType', 'in')).lower().strip()
  amount = data.get('transferAmount', data.get('amount', 0))
  content = str(
      data.get('content')
      or data.get('description')
      or data.get('memo')
      or ''
  ).strip()

  if transfer_type and transfer_type != 'in':
    return jsonify({'success': True, 'message': 'Bỏ qua giao dịch tiền ra'}), 200

  try:
    amount_int = int(float(amount))
  except (TypeError, ValueError):
    return jsonify({'success': False, 'message': 'Số tiền không hợp lệ'}), 400

  if amount_int <= 0:
    return jsonify({'success': False, 'message': 'Số tiền phải lớn hơn 0'}), 400

  if tx_id and tx_id in processed_tx_ids:
    return jsonify({'success': True, 'message': 'Giao dịch đã được xử lý trước đó'}), 200

  username = extract_username_from_content(content, users)
  if not username:
    return jsonify({
        'success': True,
        'message': f'Không tìm thấy user khớp trong nội dung: {content}'
    }), 200

  users[username]['balance'] = users[username].get('balance', 0) + amount_int
  users[username]['total_deposited'] = users[username].get('total_deposited', 0) + amount_int

  if tx_id:
    processed_tx_ids.add(tx_id)

  send_telegram_notification(
      f"✅ <b>Nạp VietQR tự động thành công — TN GAMING ROBLOX!</b>\n"
      f"User: <b>{username}</b>\n"
      f"Số tiền: <b>+{amount_int:,}đ</b>\n"
      f"Số dư mới: <b>{users[username]['balance']:,}đ</b>\n"
      f"Nội dung: <code>{content}</code>"
  )

  return jsonify({
      'success': True,
      'user': username,
      'credited': amount_int,
      'new_balance': users[username]['balance']
  }), 200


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
          f"⚔️ <b>Có đơn cày thuê mới — TN GAMING ROBLOX!</b>\nUser: {username}\nGói: {service['name']}\nTK: {username_game} | Pass: {password_game}"
      )
      flash('Đặt đơn thành công!')
      return redirect(url_for('lich_su'))
  content = f"""
  <div class="card" style="max-width: 520px; margin: 12px auto; border-color: rgba(251, 191, 36, 0.4);">
      <h2 class="vip-title" style="text-align: center; margin-top:0;">⚔️ ĐẶT CÀY THUÊ VIP</h2>
      <p style="color: var(--text-primary); text-align: center; font-weight:700; margin:6px 0;">{service['name']}</p>
      <p class="price" style="text-align: center; margin:6px 0 14px 0;">Giá: {service['price']:,}đ</p>
      <form method="POST">
          <label class="field-label">Tài khoản game:</label>
          <input type="text" name="username_game" placeholder="Nhập TK game..." required>
          <label class="field-label">Mật khẩu game:</label>
          <input type="password" name="password_game" placeholder="Nhập MK game..." required>
          <label class="field-label">Ghi chú thêm:</label>
          <textarea name="note_game" placeholder="Ghi chú yêu cầu thêm..." rows="3"></textarea>
          <button type="submit" class="btn btn-cyber" style="margin-top: 8px;">XÁC NHẬN ĐẶT ĐƠN</button>
      </form>
      <div style="text-align: center; margin-top: 14px;"><a href="/" style="color: var(--text-muted); font-size: 13px; text-decoration:none;">← Quay lại trang chủ</a></div>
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
  <div class="card" style="max-width: 440px; margin: 12px auto;">
      <h2 class="cyber-title" style="text-align: center; margin-top:0;">🔒 ĐỔI MẬT KHẨU</h2>
      <form method="POST">
          <label class="field-label">Mật khẩu cũ:</label>
          <input type="password" name="old_password" required>
          <label class="field-label">Mật khẩu mới:</label>
          <input type="password" name="new_password" required>
          <button type="submit" class="btn btn-cyber" style="margin-top: 8px;">ĐỔI MẬT KHẨU</button>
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
  send_telegram_notification(f"🛒 <b>Mua acc thành công — TN GAMING ROBLOX!</b>\nUser: {username}\nSP: {product['name']}\nAcc: {acc_info}")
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
  content = '''
  <div class="card" style="max-width: 440px; margin: 12px auto; border-color: rgba(255, 59, 92, 0.4);">
      <h2 class="vip-title" style="text-align: center; margin-top:0;">🔑 ĐĂNG NHẬP VIP</h2>
      <form method="POST">
          <label class="field-label">Tài khoản:</label>
          <input type="text" name="username" placeholder="Nhập tên tài khoản..." required>
          <label class="field-label">Mật khẩu:</label>
          <input type="password" name="password" placeholder="Nhập mật khẩu..." required>
          <button type="submit" class="btn" style="margin-top: 8px;">ĐĂNG NHẬP</button>
      </form>
  </div>
  '''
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
  content = '''
  <div class="card" style="max-width: 440px; margin: 12px auto; border-color: rgba(34, 211, 238, 0.35);">
      <h2 class="cyber-title" style="text-align: center; margin-top:0;">📝 ĐĂNG KÝ TÀI KHOẢN</h2>
      <form method="POST">
          <label class="field-label">Tài khoản:</label>
          <input type="text" name="username" placeholder="Chọn tên tài khoản..." required>
          <label class="field-label">Mật khẩu:</label>
          <input type="password" name="password" placeholder="Tạo mật khẩu..." required>
          <button type="submit" class="btn btn-cyber" style="margin-top: 8px;">ĐĂNG KÝ</button>
      </form>
  </div>
  '''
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
  send_telegram_notification(f"💳 <b>Thẻ cào mới — TN GAMING ROBLOX!</b>\nUser: {session['username']}\nTrị giá: {int(request.form['amount']):,}đ")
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
  history_html = '<div class="section-head"><h2 class="vip-title">📜 LỊCH SỬ GIAO DỊCH</h2><span class="section-tag">VIP LOGS</span></div>'
  if not user_history:
    history_html += '<div class="card" style="text-align: center; color: var(--text-muted);"><p style="margin:0;">Chưa có lịch sử giao dịch nào.</p></div>'
  else:
    for h in user_history:
      history_html += f'''
      <div class="card">
          <p style="margin: 0 0 6px 0; color: var(--text-muted); font-size:13px;"><b>Sản phẩm:</b> <span style="color:#f8fafc;">{h["product_name"]}</span></p>
          <p style="margin: 0; font-size:13px;"><b>Chi tiết tài khoản:</b> <span style="color: #34d399; font-weight: 700;">{h["account_details"]}</span></p>
      </div>
      '''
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

  private_accs_html = ''.join([
      f'<div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid rgba(148,163,184,0.14); padding:10px 0; font-size:13px;"><div><b style="color:#34d399;">🎮 {acc["account"]}</b><br><span style="color:var(--neon-gold);">📝 {acc["note"]}</span></div><a href="/admin/delete-private-acc/{acc["id"]}" class="btn-delete" onclick="return confirm(\'Xóa?\');">🗑️ XÓA</a></div>'
      for acc in private_cai_cuoc_db
  ]) if private_cai_cuoc_db else '<p style="color: var(--text-muted); font-size: 13px; margin:0;">Sổ tay trống.</p>'

  coupons_html = ''
  for c in coupons_db:
    badge_state = '<span style="color:#34d399; font-weight:700;">Đang bật</span>' if c.get('is_active', True) else '<span style="color:#fb7185; font-weight:700;">Đang tắt</span>'
    coupons_html += f'''
    <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid rgba(148,163,184,0.14); padding:10px 0; font-size:13px; gap:8px;">
        <div><b>{c["code"]}</b> (-{c["discount_amount"]:,.0f}đ) • {badge_state}</div>
        <form action="/admin/coupon/toggle/{c["id"]}" method="POST" style="margin:0;">
            <button type="submit" class="btn btn-cyber" style="width:auto; padding:6px 12px; font-size:12px;">{"Tắt" if c["is_active"] else "Bật"}</button>
        </form>
    </div>
    '''

  chat_users = sorted(list(set([m['user'] for m in messages_db])))
  chat_admin_html = ''.join([
      f'''
      <div class="card" style="background: var(--bg-input); margin-bottom: 12px;">
          <p style="margin:0 0 8px 0;"><b>Khách: <span style="color: var(--neon-cyan);">{cu}</span></b></p>
          <div style="background: rgba(15, 23, 42, 0.85); border:1px solid var(--border-subtle); padding: 10px; border-radius: 10px; max-height: 110px; overflow-y: auto; font-size: 13px; margin-bottom: 10px;">
              {''.join([f"<div style='margin-bottom:4px;'><b>{m['sender']}:</b> {m['message']}</div>" for m in messages_db if m['user'] == cu])}
          </div>
          <form method="POST" style="margin:0;">
              <input type="hidden" name="target_user" value="{cu}">
              <input type="text" name="reply_text" placeholder="Trả lời khách..." required style="margin: 0 0 8px 0;">
              <button type="submit" name="reply_msg" class="btn btn-cyber" style="padding: 8px; font-size: 12.5px;">GỬI PHẢN HỒI</button>
          </form>
      </div>
      '''
      for cu in chat_users
  ])

  cards_html = ''.join([
      f'''
      <div class="card" style="background: var(--bg-input); margin-bottom: 12px;">
          <p style="margin:0 0 6px 0;"><b>User:</b> {c["user"]} • <b>{c["type"]}</b> • <span style="color: var(--neon-gold); font-weight:700;">{c["amount"]:,}đ</span></p>
          <p style="margin:0 0 6px 0; font-size:13px; color:var(--text-muted);"><b>Info:</b> {c["info"]}</p>
          <p style="margin:0; font-size:13px;"><b>Trạng thái:</b> <span style="color: #34d399; font-weight:700;">{c["status"]}</span></p>
          {('<div style="display:flex; gap:8px; margin-top:10px;"><form action="/admin/duyet-the/' + str(c["id"]) + '" method="POST" style="margin:0; flex:1;"><button type="submit" class="btn btn-emerald" style="padding:8px; font-size:12px;">✔️ DUYỆT</button></form><form action="/admin/huy-the/' + str(c["id"]) + '" method="POST" style="margin:0; flex:1;"><button type="submit" class="btn" style="padding:8px; font-size:12px;">❌ HỦY</button></form></div>' if c['status'] == 'Đang chờ Admin duyệt' else '')}
      </div>
      '''
      for c in cards_queue
  ]) if cards_queue else '<p style="color: var(--text-muted); font-size: 13px; margin:0;">Không có thẻ cào chờ duyệt.</p>'

  checked_attr = 'checked' if cay_thue_status['is_ready'] else ''

  admin_content = f'''
  <div class="section-head">
      <h2 class="vip-title">⚙️ TRANG QUẢN TRỊ VIP PRO</h2>
      <span class="section-tag">TN GAMING</span>
  </div>

  <div class="card" style="border-color: rgba(251, 191, 36, 0.35);">
      <h3 class="vip-title" style="margin:0 0 8px 0; font-size:17px;">📒 Sổ Tay Ghi Chú Cày Cuốc</h3>
      <form method="POST">
          <input type="text" name="private_account" placeholder="username | password" required>
          <textarea name="private_note" placeholder="Ghi chú tiến độ..." rows="2" required></textarea>
          <button type="submit" name="add_private_acc" class="btn" style="margin-top: 6px;">LƯU SỔ TAY</button>
      </form>
      <div style="background: var(--bg-input); border:1px solid var(--border-subtle); padding: 12px; border-radius: 12px; margin-top: 14px; max-height: 210px; overflow-y: auto;">{private_accs_html}</div>
  </div>

  <div class="card" style="border-color: rgba(16, 185, 129, 0.35);">
      <h3 class="cyber-title" style="margin:0 0 8px 0; font-size:17px;">⚡ Trạng Thái Cày Thuê</h3>
      <form method="POST">
          <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 10px;">
              <input type="checkbox" name="is_ready" {checked_attr} style="width: 20px; height: 20px; margin:0;">
              <label style="font-size: 14px; font-weight: 700; margin: 0;">Sẵn sàng nhận đơn</label>
          </div>
          <input type="text" name="current_task" value="{cay_thue_status["current_task"]}" placeholder="Thông báo trạng thái...">
          <button type="submit" name="update_cay_thue_status" class="btn btn-emerald" style="margin-top: 6px;">CẬP NHẬT TRẠNG THÁI</button>
      </form>
  </div>

  <div class="card" style="border-color: rgba(59, 130, 246, 0.35);">
      <h3 class="cyber-title" style="margin:0 0 8px 0; font-size:17px;">⚔️ Thêm Gói Cày Thuê</h3>
      <form method="POST">
          <input type="text" name="ct_name" placeholder="Tên gói cày..." required>
          <input type="number" name="ct_price" placeholder="Giá tiền (VNĐ)" required>
          <input type="text" name="ct_desc" placeholder="Mô tả..." required>
          <button type="submit" name="add_cay_thue" class="btn btn-cyber" style="margin-top: 6px;">THÊM GÓI CÀY</button>
      </form>
  </div>

  <div class="card" style="border-color: rgba(255, 59, 92, 0.35);">
      <h3 class="vip-title" style="margin:0 0 8px 0; font-size:17px;">📦 Thêm Sản Phẩm Mới</h3>
      <form method="POST" enctype="multipart/form-data">
          <label class="field-label">Tên sản phẩm:</label>
          <input type="text" name="name" placeholder="VD: Acc V4 Full Gear..." required>
          <label class="field-label">Phân loại:</label>
          <select name="category">
              <option value="tuichon">Acc Tự Chọn</option>
              <option value="random">Acc Random / Túi Mù</option>
          </select>
          <label class="field-label">Giá tiền (VNĐ):</label>
          <input type="number" name="price" placeholder="VD: 30000" required>
          <label class="field-label">Chọn ảnh từ bộ nhớ thiết bị (Có thể chọn nhiều ảnh):</label>
          <input type="file" name="image_files" accept="image/*" multiple style="background: var(--bg-input); padding: 10px; border: 1px dashed rgba(34, 211, 238, 0.45); border-radius: 11px; cursor: pointer;">
          <label class="field-label">Mô tả ngắn:</label>
          <input type="text" name="desc" placeholder="Mô tả chi tiết acc..." required>
          <label class="field-label">Tài khoản game:</label>
          <input type="text" name="game_acc" placeholder="username | password">
          <button type="submit" name="add_product" class="btn" style="margin-top: 8px;">THÊM VÀO KHO</button>
      </form>
  </div>

  <div class="card" style="border-color: rgba(251, 191, 36, 0.35);">
      <h3 class="vip-title" style="margin:0 0 8px 0; font-size:17px;">🎟️ Mã Giảm Giá</h3>
      <form method="POST" style="margin-bottom: 14px;">
          <input type="text" name="coupon_code" placeholder="Mã (VD: GIAM5K)" required>
          <input type="number" name="discount_amount" placeholder="Số tiền giảm (VNĐ)" required>
          <input type="number" name="expires_in_days" placeholder="Số ngày hạn" required>
          <input type="number" name="max_uses" placeholder="Giới hạn lượt dùng" required>
          <button type="submit" name="add_coupon" class="btn" style="margin-top: 6px;">TẠO MÃ GIẢM GIÁ</button>
      </form>
      <div style="background: var(--bg-input); border:1px solid var(--border-subtle); padding: 12px; border-radius: 12px;">{coupons_html if coupons_html else '<p style="color:var(--text-muted); margin:0;">Trống.</p>'}</div>
  </div>

  <div class="card" style="border-color: rgba(16, 185, 129, 0.35);">
      <h3 class="cyber-title" style="margin:0 0 8px 0; font-size:17px;">💰 Cộng Tiền User</h3>
      <form method="POST">
          <input type="text" name="target_username" placeholder="Tên user..." required>
          <input type="number" name="bonus_amount" placeholder="Số tiền cộng..." required>
          <button type="submit" name="bonus_user" class="btn btn-emerald" style="margin-top: 6px;">CỘNG TIỀN NGAY</button>
      </form>
  </div>

  <div class="card" style="border-color: rgba(34, 211, 238, 0.35);">
      <h3 class="cyber-title" style="margin:0 0 10px 0; font-size:17px;">💬 Tin Nhắn Khách Hàng</h3>
      {chat_admin_html if chat_admin_html else '<p style="color:var(--text-muted); margin:0;">Chưa có tin nhắn nào.</p>'}
  </div>

  <div class="card" style="border-color: rgba(251, 191, 36, 0.35);">
      <h3 class="vip-title" style="margin:0 0 10px 0; font-size:17px;">📋 Quản Lý Thẻ Cào</h3>
      {cards_html}
  </div>
  '''
  return render_template_string(BASE_HTML, content=admin_content, users=users)


if __name__ == '__main__':
  app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)))
