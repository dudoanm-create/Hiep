# ===== FLASK SERVER - RENDER DEPLOY =====
from flask import Flask, request, jsonify
from flask_cors import CORS
import threading
import random
import time
import requests
import re

app = Flask(__name__)
CORS(app)

# ===== CẤU HÌNH =====
PROXY_LIST = [
    "190.221.139.18:8080",
    "45.61.125.244:6255",
    "94.250.250.154:3128",
    "147.45.60.241:1082",
]
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Mozilla/5.0 (iPhone; CPU iPhone OS 16_0) AppleWebKit/605.1.15",
    "Mozilla/5.0 (Linux; Android 12) AppleWebKit/537.36",
]

# ===== PROXY ROTATOR =====
class ProxyRotator:
    def __init__(self, proxy_list=None):
        self.proxies = proxy_list or PROXY_LIST.copy()
        self.index = 0
        self.lock = threading.Lock()
    
    def get(self):
        with self.lock:
            if not self.proxies:
                return None
            proxy = self.proxies[self.index]
            self.index = (self.index + 1) % len(self.proxies)
            return {'http': f'http://{proxy}', 'https': f'http://{proxy}'}
    
    def get_random(self):
        if not self.proxies:
            return None
        proxy = random.choice(self.proxies)
        return {'http': f'http://{proxy}', 'https': f'http://{proxy}'}
    
    def add_proxy(self, proxy):
        if proxy not in self.proxies:
            self.proxies.append(proxy)
            return True
        return False

proxy_rotator = ProxyRotator()

# ===== BIẾN TOÀN CỤC =====
stats = {
    'facebook': {'views': 0, 'likes': 0},
    'instagram': {'views': 0, 'likes': 0},
    'tiktok': {'views': 0, 'likes': 0},
    'youtube': {'views': 0, 'likes': 0}
}
ddos_status = {'running': False, 'sent': 0, 'target': ''}

# ===== REQUEST HELPER =====
def _request(url, method='GET', data=None, headers=None):
    proxy = proxy_rotator.get()
    headers = headers or {}
    headers['User-Agent'] = random.choice(USER_AGENTS)
    try:
        if method.upper() == 'GET':
            resp = requests.get(url, headers=headers, proxies=proxy, timeout=10)
        else:
            resp = requests.post(url, headers=headers, data=data, proxies=proxy, timeout=10)
        return resp
    except Exception as e:
        print(f"[-] Lỗi: {e}")
        return None

# ===== API =====
@app.route('/')
def home():
    return jsonify({'message': 'VanHiep Buff Tool API', 'status': 'running'})

@app.route('/api/ping')
def ping():
    return jsonify({
        'message': 'pong',
        'status': 'ok',
        'proxies': len(proxy_rotator.proxies)
    })

@app.route('/api/buff_tiktok', methods=['POST'])
def buff_tiktok():
    data = request.json
    url = data.get('url')
    views = data.get('views', 25)
    likes = data.get('likes', 25)
    
    # Hỗ trợ link rút gọn vt.tiktok.com
    if 'vt.tiktok.com' in url:
        try:
            resp = requests.get(url, timeout=5, allow_redirects=True)
            url = resp.url
        except:
            pass
    
    video_id = re.search(r'/video/(\d+)', url)
    if not video_id:
        video_id = re.search(r'/v/(\d+)', url)
    if not video_id:
        video_id = re.search(r'video_id=(\d+)', url)
    video_id = video_id.group(1) if video_id else '123456789'
    
    # View
    view_count = 0
    for i in range(min(views, 500)):
        view_url = f"https://www.tiktok.com/@user/video/{video_id}?t={int(time.time())}"
        resp = _request(view_url)
        if resp and resp.status_code in [200, 302, 404]:
            view_count += 1
        time.sleep(random.uniform(0.3, 0.7))
    
    # Like
    like_count = 0
    for i in range(min(likes, 300)):
        like_url = "https://www.tiktok.com/api/v1/like"
        data_post = {'item_id': video_id, 'type': '1'}
        resp = _request(like_url, method='POST', data=data_post)
        if resp and resp.status_code in [200, 302]:
            like_count += 1
        time.sleep(random.uniform(0.5, 1.5))
    
    stats['tiktok']['views'] += view_count
    stats['tiktok']['likes'] += like_count
    
    return jsonify({
        'success': True,
        'stats': stats['tiktok'],
        'message': f'Buff TT: {view_count} views, {like_count} likes'
    })

@app.route('/api/status')
def get_status():
    return jsonify({
        'stats': stats,
        'ddos': {'running': ddos_status['running'], 'sent': ddos_status['sent']},
        'proxies': len(proxy_rotator.proxies)
    })

# ===== CHẠY SERVER =====
if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)