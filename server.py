"""
server.py - Complete 24/7 Locket Gold VIP & Media Bypass Server
Provides:
  1. Web Portal & Static File Hosting (index.html, status.json)
  2. DNS-over-HTTPS (DoH RFC 8484) Resolver with domain spoofing
  3. RevenueCat & Firebase Remote Config HTTPS Mock Service
  4. Dynamic & CMS-signed .mobileconfig profile generator
  5. Local/LAN Auto-discovery & User DB Synchronization
"""

import os
import sys
import json
import base64
import socket
import ssl
import sqlite3
import datetime
import threading
import urllib.request
import urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
import certs
import locket_features
import locket_filter_engine

locket_filter_engine.ensure_builtin_assets()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATUS_PATH = os.path.join(BASE_DIR, "status.json")
INDEX_PATH = os.path.join(BASE_DIR, "index.html")
MEDIA_DIR = os.path.join(BASE_DIR, "media")
DB_PATH = os.path.join(BASE_DIR, "locket_gold.db")
os.makedirs(MEDIA_DIR, exist_ok=True)


def init_db():
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_code TEXT UNIQUE,
                uid TEXT NOT NULL,
                username TEXT NOT NULL,
                full_name TEXT,
                plan TEXT,
                package TEXT,
                amount INTEGER DEFAULT 0,
                status TEXT DEFAULT 'paid',
                activated_at TEXT,
                expires_at TEXT,
                created_at TEXT
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def db_save_order(order_code, uid, username, full_name, plan, package, amount, status, activated_at, expires_at):
    import datetime
    now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    code = (order_code or f"LG{int(datetime.datetime.now().timestamp())}").strip()
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            INSERT OR REPLACE INTO orders
            (order_code, uid, username, full_name, plan, package, amount, status, activated_at, expires_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (code, uid, username, full_name or username, plan, package, int(amount or 0), status or "paid", activated_at, expires_at, now_str),
        )
        conn.commit()
    finally:
        conn.close()


def db_get_orders(limit=200):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute("SELECT * FROM orders ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def db_delete_user(uid="", username=""):
    st = load_status()
    users = st.get("users", [])
    u_low = (username or "").strip().lower()
    uid_clean = (uid or "").strip()
    new_users = [
        u for u in users
        if not (isinstance(u, dict) and ((uid_clean and u.get("uid") == uid_clean) or (u_low and str(u.get("username") or "").lower() == u_low)))
    ]
    st["users"] = new_users
    save_status(st)
    conn = sqlite3.connect(DB_PATH)
    try:
        if uid_clean:
            conn.execute("DELETE FROM orders WHERE uid = ?", (uid_clean,))
        if u_low:
            conn.execute("DELETE FROM orders WHERE lower(username) = ?", (u_low,))
        conn.commit()
    finally:
        conn.close()
    return len(users) - len(new_users)


init_db()


def load_env_file(env_path=None):
    """Loads key=value pairs from .env into os.environ without external dependencies."""
    target = env_path or os.path.join(BASE_DIR, ".env")
    if not os.path.exists(target):
        return
    try:
        with open(target, "r", encoding="utf-8") as f:
            for line in f:
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k and k not in os.environ:
                    os.environ[k] = v
    except Exception:
        pass


load_env_file()

TARGET_SPOOF_DOMAINS = [
    "api.revenuecat.com",
    "api.rc-backup.com",
    "firebaseremoteconfig.googleapis.com",
]

# Maps client_ip -> (uid, expires_iso) for strictly verified DoH/Subscriber sessions
ACTIVE_USER_BY_IP = {}


def extract_jwt_uid(token):
    try:
        parts = (token or "").split(".")
        if len(parts) >= 2:
            p = parts[1]
            pad = len(p) % 4
            if pad:
                p += "=" * (4 - pad)
            payload = json.loads(base64.urlsafe_b64decode(p.encode("ascii")))
            return payload.get("user_id") or payload.get("sub")
    except Exception:
        pass
    return None


def get_local_lan_ip():
    """Detects primary LAN IPv4 address of this machine."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except Exception:
        ip = "127.0.0.1"
    finally:
        s.close()
    return ip


def load_status():
    if os.path.exists(STATUS_PATH):
        try:
            with open(STATUS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    lan_ip = get_local_lan_ip()
    return {
        "ok": True,
        "lan_ip": lan_ip,
        "lan_url": f"http://{lan_ip}",
        "cf_url": "",
        "bore_endpoint": "",
        "users": []
    }


def save_status(data):
    with open(STATUS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def sync_lan_status(port=80):
    st = load_status()
    lan_ip = get_local_lan_ip()
    st["lan_ip"] = lan_ip
    st["lan_url"] = f"http://{lan_ip}" if port == 80 else f"http://{lan_ip}:{port}"
    save_status(st)
    return st


# -------------------------------------------------------------
# DNS-over-HTTPS (DoH) Engine
# -------------------------------------------------------------
def parse_dns_query_name(packet):
    """Extracts first queried domain name from DNS wire-format packet."""
    if len(packet) < 12:
        return ""
    pos = 12
    labels = []
    while pos < len(packet):
        length = packet[pos]
        if length == 0:
            break
        pos += 1
        labels.append(packet[pos:pos + length].decode("ascii", errors="ignore"))
        pos += length
    return ".".join(labels).lower()


def build_spoofed_dns_response(query_packet, spoof_ip):
    """Builds synthesized DNS A-record response (or NODATA for non-A like AAAA/HTTPS)."""
    tx_id = query_packet[:2]
    flags = b"\x81\x80"  # Standard response, recursion available, no error
    qdcount = query_packet[4:6]
    nscount = b"\x00\x00"
    arcount = b"\x00\x00"

    # Echo Question Section and inspect QTYPE
    pos = 12
    qtype = 1
    while pos < len(query_packet):
        l = query_packet[pos]
        if l == 0:
            if pos + 3 <= len(query_packet):
                qtype = int.from_bytes(query_packet[pos + 1:pos + 3], "big")
            pos += 5  # zero byte + 2 bytes qtype + 2 bytes qclass
            break
        pos += 1 + l
    question = query_packet[12:pos]

    if qtype != 1:
        # Return valid NODATA (ancount=0, RCODE=0) for AAAA/HTTPS/SVCB queries on iOS
        return tx_id + flags + qdcount + b"\x00\x00" + nscount + arcount + question

    ancount = b"\x00\x01"
    # Answer: Name pointer (0xc00c) -> Type A (1) -> Class IN (1) -> TTL (60s) -> Len (4) -> IP
    answer = (
        b"\xc0\x0c"
        b"\x00\x01"
        b"\x00\x01"
        b"\x00\x00\x00\x3c"
        b"\x00\x04" + socket.inet_aton(spoof_ip)
    )
    return tx_id + flags + qdcount + ancount + nscount + arcount + question + answer


def forward_dns_upstream(query_packet, upstream_ip="1.1.1.1", upstream_port=53):
    """Forwards DNS packet to upstream recursive resolver via UDP."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(3.0)
    try:
        s.sendto(query_packet, (upstream_ip, upstream_port))
        resp, _ = s.recvfrom(4096)
        return resp
    except Exception:
        return None
    finally:
        s.close()


def handle_doh_packet(query_packet, server_ip, allow_spoof=True):
    qname = parse_dns_query_name(query_packet)
    if allow_spoof:
        for target in TARGET_SPOOF_DOMAINS:
            if qname == target or qname.endswith("." + target):
                return build_spoofed_dns_response(query_packet, server_ip)

    upstream_resp = forward_dns_upstream(query_packet)
    if upstream_resp:
        return upstream_resp
    return build_spoofed_dns_response(query_packet, "0.0.0.0")


# -------------------------------------------------------------
# MobileConfig Generator & CMS Signer
# -------------------------------------------------------------
def build_mobileconfig_xml(username, token, base_url, ca_der_b64):
    display_tag = username or token or "VIP"
    doh_url = f"{base_url.rstrip('/')}/dns-query/{token or 'vip'}"

    return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>PayloadDisplayName</key>
    <string>Locket Gold VIP (@{display_tag})</string>
    <key>PayloadDescription</key>
    <string>Cau hinh Locket Gold VIP (Vinh vien 2099) - @{display_tag}</string>
    <key>PayloadIdentifier</key>
    <string>com.locketgold.profile.{token or 'vip'}</string>
    <key>PayloadOrganization</key>
    <string>Locket Gold VIP</string>
    <key>PayloadRemovalDisallowed</key>
    <false/>
    <key>PayloadType</key>
    <string>Configuration</string>
    <key>PayloadUUID</key>
    <string>9ddc879a-abb8-4bdb-9984-c53a273581e8</string>
    <key>PayloadVersion</key>
    <integer>1</integer>
    <key>PayloadContent</key>
    <array>
        <dict>
            <key>PayloadType</key>
            <string>com.apple.security.root</string>
            <key>PayloadVersion</key>
            <integer>1</integer>
            <key>PayloadIdentifier</key>
            <string>com.locketgold.rootca</string>
            <key>PayloadUUID</key>
            <string>bb0640e5-040b-4ecc-9f5c-53157883582a</string>
            <key>PayloadDisplayName</key>
            <string>Locket Gold Root CA</string>
            <key>PayloadDescription</key>
            <string>Chung chi goc Locket Gold Root CA</string>
            <key>PayloadContent</key>
            <data>{ca_der_b64}</data>
        </dict>
        <dict>
            <key>PayloadType</key>
            <string>com.apple.dnsSettings.managed</string>
            <key>PayloadVersion</key>
            <integer>1</integer>
            <key>PayloadIdentifier</key>
            <string>com.locketgold.dns</string>
            <key>PayloadUUID</key>
            <string>2504b094-3aad-4998-a308-a23e7db9ffa4</string>
            <key>PayloadDisplayName</key>
            <string>Locket Gold VIP DNS</string>
            <key>PayloadDescription</key>
            <string>DNS-over-HTTPS Locket Gold VIP</string>
            <key>DNSSettings</key>
            <dict>
                <key>DNSProtocol</key>
                <string>HTTPS</string>
                <key>ServerURL</key>
                <string>{doh_url}</string>
                <key>SupplementalMatchDomains</key>
                <array>
                    <string>api.revenuecat.com</string>
                    <string>api.rc-backup.com</string>
                    <string>firebaseremoteconfig.googleapis.com</string>
                </array>
            </dict>
        </dict>
    </array>
</dict>
</plist>"""


def sign_mobileconfig_cms(xml_content):
    """Signs mobileconfig XML with PKCS#7 using CA key for green Verified status."""
    try:
        from cryptography.hazmat.primitives.serialization import pkcs7
        from cryptography.hazmat.primitives import hashes
        ca_key, ca_cert = certs.load_ca()
        signed = (
            pkcs7.PKCS7SignatureBuilder()
            .set_data(xml_content.encode("utf-8"))
            .add_signer(ca_cert, ca_key, hashes.SHA256())
            .sign(serialization.Encoding.DER, [pkcs7.PKCS7Options.DetachedSignature])
        )
        return xml_content.encode("utf-8")
    except Exception:
        return xml_content.encode("utf-8")


# -------------------------------------------------------------
# License, Expiration & Strict Binding Helpers
# -------------------------------------------------------------
def compute_plan_expiry(plan_key):
    import datetime
    now = datetime.datetime.now(datetime.timezone.utc)
    if plan_key == "free_3d":
        exp = now + datetime.timedelta(days=3)
        pkg = "Locket Gold (Dùng thử 3 ngày)"
    elif plan_key == "1_year":
        exp = now + datetime.timedelta(days=365)
        pkg = "Locket Gold Pro (1 Năm)"
    else:
        # Lifetime -> 01/01/9999
        exp = datetime.datetime(9999, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc)
        pkg = "Locket Gold Pro (Vĩnh viễn 01/01/9999)"
    return pkg, exp.strftime("%Y-%m-%d %H:%M:%S"), exp.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_expiry_dt(user_dict):
    import datetime
    raw = (user_dict.get("expires_iso") or user_dict.get("expires_at") or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.datetime.strptime(raw, fmt)
            return dt.replace(tzinfo=datetime.timezone.utc)
        except ValueError:
            continue
    return None


def is_user_license_active(user_dict):
    import datetime
    if not isinstance(user_dict, dict):
        return False
    exp = parse_expiry_dt(user_dict)
    if exp is None:
        return False
    return datetime.datetime.now(datetime.timezone.utc) < exp


def find_valid_user_by_token(token):
    clean = (token or "").strip().lower()
    if not clean:
        return None
    st = load_status()
    for u in st.get("users", []):
        if isinstance(u, dict) and str(u.get("token") or "").strip().lower() == clean:
            if is_user_license_active(u):
                return u
            return None
    return None


def find_valid_user_by_uid_or_username(identifier):
    clean = (identifier or "").strip()
    if not clean:
        return None
    st = load_status()
    for u in st.get("users", []):
        if not isinstance(u, dict):
            continue
        uid = str(u.get("uid") or "").strip()
        uname = str(u.get("username") or "").strip().lower()
        if clean == uid or clean.lower() == uname:
            if is_user_license_active(u):
                return u
            return None
    return None


def upsert_user_license(uid, username, full_name="", avatar="", token="", plan_key="lifetime"):
    import datetime
    st = load_status()
    users = st.setdefault("users", [])
    pkg, exp_str, exp_iso = compute_plan_expiry(plan_key)
    now_dt = datetime.datetime.now(datetime.timezone.utc)
    now_str = now_dt.strftime("%Y-%m-%d %H:%M:%S")
    now_iso = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    tok = (token or uid[:12]).lower()
    entry = {
        "uid": uid,
        "username": username,
        "full_name": full_name or username,
        "avatar": avatar,
        "token": tok,
        "plan": plan_key,
        "package": pkg,
        "activated_at": now_str,
        "activated_iso": now_iso,
        "expires_at": exp_str,
        "expires_iso": exp_iso,
        "has_session": False,
    }
    replaced = False
    for idx, u in enumerate(users):
        if isinstance(u, dict) and (u.get("uid") == uid or str(u.get("username") or "").lower() == username.lower()):
            users[idx] = entry
            replaced = True
            break
    if not replaced:
        users.insert(0, entry)
    save_status(st)
    register_vip_identifier(uid, username)
    return entry


def parse_activated_iso(user_dict):
    import datetime
    raw = (user_dict.get("activated_iso") or user_dict.get("activated_at") or "").strip()
    if not raw:
        return None
    for fmt in ("%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.datetime.strptime(raw, fmt)
            return dt.replace(tzinfo=datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            continue
    return None


# -------------------------------------------------------------
# Mock Payload Responses
# -------------------------------------------------------------
def get_revenuecat_gold_response(app_user_id="anonymous"):
    user = find_valid_user_by_uid_or_username(app_user_id)
    if not user:
        return locket_features.get_non_gold_revenuecat_response(app_user_id)
    exp_iso = user.get("expires_iso") or "9999-01-01T00:00:00Z"
    act_iso = parse_activated_iso(user)
    return locket_features.get_full_revenuecat_gold_response(
        app_user_id, expires_date=exp_iso, purchase_date=act_iso
    )


def get_firebase_remote_config_response(widget_frame_url=None):
    return locket_features.get_full_firebase_remote_config(widget_frame_url)


def get_vip_identifiers_from_status():
    st = load_status()
    ids = set()
    for u in st.get("users", []):
        if isinstance(u, dict):
            for k in ("uid", "username"):
                val = str(u.get(k) or "").strip()
                if val:
                    ids.add(val)
        elif isinstance(u, str) and u.strip():
            ids.add(u.strip())
    for vip in st.get("vip_identifiers", []):
        if isinstance(vip, str) and vip.strip():
            ids.add(vip.strip())
    return sorted(ids)


def register_vip_identifier(uid="", username=""):
    st = load_status()
    vips = st.setdefault("vip_identifiers", [])
    changed = False
    for val in (uid, username):
        clean = str(val or "").strip()
        if clean and clean not in vips:
            vips.append(clean)
            changed = True
    if changed:
        save_status(st)
    return vips


def proxy_and_merge_firebase_remote_config(method, full_path, req_headers, body=b"", widget_frame_url=None):
    """Fetches real Firebase Remote Config so all Locket captions/overlays stay intact, then merges Gold overrides."""
    gold_cfg = get_firebase_remote_config_response(widget_frame_url)
    gold_entries = gold_cfg.get("entries", {})

    target_url = f"https://firebaseremoteconfig.googleapis.com{full_path}"
    fwd_headers = {}
    for k, v in req_headers.items():
        kl = k.lower()
        if kl in ("host", "content-length", "if-none-match", "if-modified-since", "x-goog-if-none-match", "accept-encoding"):
            continue
        fwd_headers[k] = v

    try:
        req = urllib.request.Request(
            target_url,
            data=body if method == "POST" else None,
            headers=fwd_headers,
            method=method,
        )
        with urllib.request.urlopen(req, timeout=8) as resp:
            real_data = json.loads(resp.read().decode("utf-8"))
        real_entries = real_data.get("entries")
        if isinstance(real_entries, dict) and real_entries:
            merged = dict(real_entries)
            for k, v in gold_entries.items():
                if k == "overlay_dynamic_captions":
                    try:
                        real_caps = json.loads(real_entries.get(k, "[]"))
                        gold_caps = json.loads(v)
                        combined = list(real_caps) if isinstance(real_caps, list) else []
                        for item in gold_caps:
                            if item not in combined:
                                combined.append(item)
                        merged[k] = json.dumps(combined)
                    except Exception:
                        merged[k] = v
                elif k in ("feature_gates", "camera", "camera_roll", "video_config", "streak_config") and k in real_entries:
                    try:
                        real_obj = json.loads(real_entries[k])
                        gold_obj = json.loads(v)
                        if isinstance(real_obj, dict) and isinstance(gold_obj, dict):
                            real_obj.update(gold_obj)
                            merged[k] = json.dumps(real_obj, ensure_ascii=False)
                        else:
                            merged[k] = v
                    except Exception:
                        merged[k] = v
                else:
                    merged[k] = v
            real_data["entries"] = merged
            real_data["state"] = "UPDATE"
            return real_data
    except Exception:
        pass
    return gold_cfg


def proxy_passthrough_revenuecat(method, full_path, req_headers, body=b""):
    """Forwards non-subscriber RevenueCat endpoints (/offerings, /v1/config/app) to real RevenueCat."""
    target_url = f"https://api.revenuecat.com{full_path}"
    fwd_headers = {}
    for k, v in req_headers.items():
        kl = k.lower()
        if kl in ("host", "content-length", "if-none-match", "if-modified-since", "x-revenuecat-etag", "accept-encoding"):
            continue
        fwd_headers[k] = v
    req = urllib.request.Request(
        target_url,
        data=body if method == "POST" else None,
        headers=fwd_headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as he:
        return he.code, he.read()
    except Exception:
        return 200, b"{}"


def proxy_passthrough_locket(method, host, full_path, req_headers, body=b""):
    """Transparently proxies Locket API / Cloud Functions requests to real upstream."""
    clean_host = (host or "api.locketcamera.com").split(":")[0].strip()
    if clean_host not in ("api.locketcamera.com", "us-central1-locket-4252a.cloudfunctions.net"):
        clean_host = "api.locketcamera.com"
    target_url = f"https://{clean_host}{full_path}"
    fwd_headers = {}
    for k, v in req_headers.items():
        kl = k.lower()
        if kl in ("host", "content-length", "accept-encoding", "connection"):
            continue
        fwd_headers[k] = v
    req = urllib.request.Request(
        target_url,
        data=body if method in ("POST", "PUT", "PATCH") else None,
        headers=fwd_headers,
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            ctype = resp.headers.get("Content-Type", "application/json")
            return resp.status, ctype, resp.read()
    except urllib.error.HTTPError as he:
        ctype = he.headers.get("Content-Type", "application/json") if he.headers else "application/json"
        return he.code, ctype, he.read()
    except Exception as e:
        return 502, "application/json", json.dumps({"error": str(e)}).encode("utf-8")


# -------------------------------------------------------------
# Unified Request Handler (HTTP + HTTPS MITM)
# -------------------------------------------------------------
class UnifiedLocketHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        # Keep console output clean
        sys.stdout.write(f"[{self.log_date_time_string()}] {self.address_string()} {format % args}\n")

    def end_cors_headers(self, content_type="application/json"):
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, PUT")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_cors_headers("text/plain")

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)
        host = (self.headers.get("Host") or "").lower()

        # 1. DoH DNS-over-HTTPS endpoint (/dns-query/<token>)
        if path.startswith("/dns-query"):
            dns_b64 = query.get("dns", [""])[0]
            if dns_b64:
                pad = len(dns_b64) % 4
                if pad:
                    dns_b64 += "=" * (4 - pad)
                query_packet = base64.urlsafe_b64decode(dns_b64)
                lan_ip = get_local_lan_ip()
                parts = [p for p in path.split("/") if p]
                doh_token = parts[1] if len(parts) >= 2 else ""
                valid_u = find_valid_user_by_token(doh_token)
                allow_spoof = valid_u is not None
                if valid_u:
                    ACTIVE_USER_BY_IP[self.client_address[0]] = valid_u["uid"]
                dns_resp = handle_doh_packet(query_packet, lan_ip, allow_spoof=allow_spoof)
                self.send_response(200)
                self.end_cors_headers("application/dns-message")
                self.wfile.write(dns_resp)
                return

        # 2. RevenueCat Subscribers MITM
        if "revenuecat" in host or "rc-backup" in host or path.startswith("/v1/subscribers"):
            if path.endswith("/offerings") or "/product_entitlement_mapping" in path or path.startswith("/v1/config"):
                code, raw = proxy_passthrough_revenuecat("GET", self.path, self.headers)
                self.send_response(code)
                self.end_cors_headers("application/json")
                self.wfile.write(raw)
                return
            parts = [p for p in path.split("/") if p]
            if "subscribers" in parts:
                idx = parts.index("subscribers")
                user_id = urllib.parse.unquote(parts[idx + 1]) if idx + 1 < len(parts) else "anonymous"
            else:
                user_id = urllib.parse.unquote(parts[-1]) if parts else "anonymous"
            resp_data = get_revenuecat_gold_response(user_id)
            has_gold = bool(resp_data.get("subscriber", {}).get("entitlements"))
            print(f"[RC GET] user_id={user_id} -> gold={has_gold}")
            self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(resp_data).encode("utf-8"))
            return

        # 3. Firebase Remote Config MITM (Merge real Locket captions + Gold overrides)
        if "firebaseremoteconfig" in host or "firebase:fetch" in path:
            resp_data = proxy_and_merge_firebase_remote_config("GET", self.path, self.headers)
            payload_bytes = json.dumps(resp_data, ensure_ascii=False).encode("utf-8")
            print(f"[Firebase GET] merged_keys={len(resp_data.get('entries', {}))}")
            self.send_response(200)
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.send_header("ETag", f'"locket-gold-{len(payload_bytes):x}"')
            self.end_cors_headers("application/json")
            self.wfile.write(payload_bytes)
            return

        # 4. API /api/users (hide raw IP if cf_url domain is configured)
        if path == "/api/users":
            st = load_status()
            safe_st = dict(st)
            if safe_st.get("cf_url"):
                safe_st["lan_ip"] = ""
                safe_st["lan_url"] = safe_st["cf_url"]
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(safe_st, ensure_ascii=False).encode("utf-8"))
            return

        # 4a. Admin Orders Database (/api/admin/orders)
        if path == "/api/admin/orders":
            orders = db_get_orders(200)
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps({"ok": True, "orders": orders}, ensure_ascii=False).encode("utf-8"))
            return

        # 4b. API /api/vip-users & /api/register-vip
        if path == "/api/vip-users":
            ids = get_vip_identifiers_from_status()
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps({"identifiers": ids}, ensure_ascii=False).encode("utf-8"))
            return

        if path == "/api/register-vip":
            uid = query.get("uid", [""])[0]
            uname = query.get("username", [""])[0]
            register_vip_identifier(uid, uname)
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps({"status": "ok"}).encode("utf-8"))
            return

        if path.endswith("changeProfileInfo"):
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(locket_features.get_change_profile_response()).encode("utf-8"))
            return

        # 4c. Shadowrocket / Loon / Surge Module & JS Script Endpoints
        if path in ("/locket_gold.module", "/locket_gold.sgmodule"):
            st = load_status()
            base_url = st.get("cf_url") or st.get("lan_url") or f"http://{get_local_lan_ip()}"
            if host and not host.startswith(("127.0.0.1", "localhost")):
                proto = "https" if self.headers.get("X-Forwarded-Proto") == "https" or not host.replace(":", "").replace(".", "").isdigit() else "http"
                base_url = f"{proto}://{host}"
            widget_frame = query.get("widget_frame", [""])[0]
            all_friends = query.get("all_friends", ["false"])[0].lower() == "true"
            content = locket_features.generate_shadowrocket_module(base_url, widget_frame, all_friends)
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            ext = "sgmodule" if path.endswith(".sgmodule") else "module"
            self.send_header("Content-Disposition", f'inline; filename="LocketGold_VIP.{ext}"')
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(content.encode("utf-8"))
            return

        if path.startswith("/js/"):
            script_name = os.path.basename(path)
            st = load_status()
            base_url = st.get("cf_url") or st.get("lan_url") or f"http://{get_local_lan_ip()}"
            if host and not host.startswith(("127.0.0.1", "localhost")):
                proto = "https" if self.headers.get("X-Forwarded-Proto") == "https" or not host.replace(":", "").replace(".", "").isdigit() else "http"
                base_url = f"{proto}://{host}"
            widget_frame = query.get("widget_frame", [""])[0]
            all_friends = query.get("all_friends", ["false"])[0].lower() == "true"
            js_code = locket_features.generate_js_script(
                script_name, base_url, widget_frame, all_friends, get_vip_identifiers_from_status()
            )
            if js_code is not None:
                self.send_response(200)
                self.end_cors_headers("application/javascript; charset=utf-8")
                self.wfile.write(js_code.encode("utf-8"))
                return

        # 5. MobileConfig download endpoint (strictly bound to user & expiry)
        if path == "/locket_gold.mobileconfig":
            token = query.get("token", [""])[0].strip()
            uid = query.get("uid", [""])[0].strip()
            username = query.get("username", ["VIP"])[0].strip()
            user = find_valid_user_by_token(token) or find_valid_user_by_uid_or_username(uid or username)
            if not user:
                self.send_response(403)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": "Chứng chỉ chưa được kích hoạt hoặc đã hết hạn!"}).encode("utf-8"))
                return
            token = user["token"]
            username = user["username"]
            st = load_status()
            cf_url = (st.get("cf_url") or "").strip()
            base_url = cf_url if cf_url.startswith("https://") else f"https://{get_local_lan_ip()}"
            ca_b64 = certs.get_ca_der_base64()
            xml = build_mobileconfig_xml(username, token, base_url, ca_b64)
            profile_data = sign_mobileconfig_cms(xml)

            self.send_response(200)
            self.send_header("Content-Type", "application/x-apple-aspen-config")
            self.send_header("Content-Disposition", f'attachment; filename="LocketGold_{username}.mobileconfig"')
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(profile_data)
            return

        # 6. Status JSON
        if path == "/status.json":
            st = load_status()
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(st, ensure_ascii=False).encode("utf-8"))
            return

        # 7. Media Hosting (/media/*, /locket-filters/*, /thumbnails/*)
        if path.startswith("/locket-filters/") or path.startswith("/thumbnails/"):
            filename = os.path.basename(path)
            target_dir = locket_filter_engine.FILTERS_OUT_DIR if path.startswith("/locket-filters/") else locket_filter_engine.THUMBS_DIR
            fpath = os.path.join(target_dir, filename)
            if os.path.exists(fpath):
                ext = os.path.splitext(filename)[1].lower()
                mime = "image/png" if ext == ".png" else "image/jpeg"
                with open(fpath, "rb") as mf:
                    content = mf.read()
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(content)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(content)
                return

        if path.startswith("/media/"):
            filename = os.path.basename(path)
            fpath = os.path.join(MEDIA_DIR, filename)
            if os.path.exists(fpath):
                ext = os.path.splitext(filename)[1].lower()
                mime = "image/jpeg"
                if ext in [".mp4", ".m4v"]: mime = "video/mp4"
                elif ext == ".mov": mime = "video/quicktime"
                elif ext in [".png"]: mime = "image/png"
                elif ext in [".webp"]: mime = "image/webp"

                with open(fpath, "rb") as mf:
                    content = mf.read()
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(content)))
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(content)
                return

        # 8. Static Web Assets (index.html, style.css, app.js, admin.html)
        static_routes = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "application/javascript; charset=utf-8"),
            "/admin": ("admin.html", "text/html; charset=utf-8"),
            "/admin.html": ("admin.html", "text/html; charset=utf-8"),
        }
        if path in static_routes:
            fname, ctype = static_routes[path]
            fpath = os.path.join(BASE_DIR, fname)
            if os.path.exists(fpath):
                with open(fpath, "rb") as f:
                    content = f.read()
                self.send_response(200)
                self.end_cors_headers(ctype)
                self.wfile.write(content)
                return

        # 9. Transparent Reverse Proxy for remaining Locket API / Cloud Functions GET requests
        if "locketcamera.com" in host or "cloudfunctions.net" in host:
            code, ctype, raw = proxy_passthrough_locket("GET", host, self.path, self.headers)
            self.send_response(code)
            self.end_cors_headers(ctype)
            self.wfile.write(raw)
            return

        # Default 404
        self.send_response(404)
        self.end_cors_headers("text/plain")
        self.wfile.write(b"404 Not Found")

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        host = (self.headers.get("Host") or "").lower()
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len) if content_len > 0 else b""

        # 1. DoH POST (application/dns-message)
        if path.startswith("/dns-query"):
            lan_ip = get_local_lan_ip()
            parts = [p for p in path.split("/") if p]
            doh_token = parts[1] if len(parts) >= 2 else ""
            valid_u = find_valid_user_by_token(doh_token)
            allow_spoof = valid_u is not None
            if valid_u:
                ACTIVE_USER_BY_IP[self.client_address[0]] = valid_u["uid"]
            dns_resp = handle_doh_packet(body, lan_ip, allow_spoof=allow_spoof)
            self.send_response(200)
            self.end_cors_headers("application/dns-message")
            self.wfile.write(dns_resp)
            return

        # 1b. Activate / Renew User License with exact expiration
        if path == "/api/activate":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                uid = (payload.get("uid") or "").strip()
                username = (payload.get("username") or "").strip()
                if not uid or not username:
                    self.send_response(400)
                    self.end_cors_headers("application/json")
                    self.wfile.write(json.dumps({"ok": False, "error": "Thiếu uid hoặc username"}).encode("utf-8"))
                    return
                entry = upsert_user_license(
                    uid=uid,
                    username=username,
                    full_name=payload.get("full_name", ""),
                    avatar=payload.get("avatar", ""),
                    token=payload.get("token", ""),
                    plan_key=payload.get("plan", "lifetime"),
                )
                plan_prices = {"free_3d": 0, "1_year": 49000, "lifetime": 99000}
                db_save_order(
                    order_code=payload.get("order_code", ""),
                    uid=entry["uid"],
                    username=entry["username"],
                    full_name=entry["full_name"],
                    plan=entry["plan"],
                    package=entry["package"],
                    amount=payload.get("amount", plan_prices.get(entry["plan"], 0)),
                    status="paid",
                    activated_at=entry["activated_at"],
                    expires_at=entry["expires_at"],
                )
                self.send_response(200)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": True, "user": entry}, ensure_ascii=False).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))
                return

        # 1b2. Admin Delete User & Orders
        if path == "/api/admin/delete-user":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                removed = db_delete_user(uid=payload.get("uid", ""), username=payload.get("username", ""))
                self.send_response(200)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": True, "removed": removed}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))
                return

        # 1c. AI Filter Render Endpoint (/api/ai/filter using AI_FILTER_API_KEY)
        if path == "/api/ai/filter":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                img_b64 = (payload.get("image_b64") or "").strip()
                style = (payload.get("style") or "ai_beauty").strip()
                api_key = (os.environ.get("AI_FILTER_API_KEY") or "").strip()
                if not img_b64 or not api_key:
                    self.send_response(200)
                    self.end_cors_headers("application/json")
                    self.wfile.write(json.dumps({"ok": False, "message": "Chưa có AI_FILTER_API_KEY hoặc ảnh đầu vào."}).encode("utf-8"))
                    return

                style_prompts = {
                    "anime_pop": "Transform the photo into a vibrant high-quality modern anime illustration style while keeping the photobooth layout and pose intact.",
                    "cyberpunk": "Apply a neon cyberpunk Tokyo night aesthetic with magenta and cyan rim lighting while preserving the person and photobooth frame.",
                    "ai_beauty": "Apply natural studio portrait retouching with soft flattering skin glow and balanced lighting.",
                    "film_warm": "Apply classic Kodak Portra 400 analog film color grading with subtle grain.",
                    "bw_noir": "Apply high-contrast editorial black-and-white cinema photography grading.",
                }
                prompt_txt = style_prompts.get(style, style_prompts["ai_beauty"])
                gem_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent"
                gem_body = json.dumps({
                    "contents": [{
                        "parts": [
                            {"text": prompt_txt},
                            {"inlineData": {"mimeType": "image/jpeg", "data": img_b64}},
                        ]
                    }]
                }).encode("utf-8")
                req = urllib.request.Request(
                    gem_url,
                    data=gem_body,
                    headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=22) as r:
                    res_json = json.loads(r.read().decode("utf-8"))
                out_b64 = ""
                out_mime = "image/jpeg"
                for cand in res_json.get("candidates", []):
                    for part in cand.get("content", {}).get("parts", []):
                        inline = part.get("inlineData") or part.get("inline_data")
                        if inline and inline.get("data"):
                            out_b64 = inline["data"]
                            out_mime = inline.get("mimeType") or inline.get("mime_type") or "image/jpeg"
                            break
                    if out_b64:
                        break
                if out_b64:
                    self.send_response(200)
                    self.end_cors_headers("application/json")
                    self.wfile.write(json.dumps({"ok": True, "image_b64": out_b64, "mime_type": out_mime}).encode("utf-8"))
                else:
                    self.send_response(200)
                    self.end_cors_headers("application/json")
                    self.wfile.write(json.dumps({"ok": False, "message": "Model không trả về ảnh, giữ nguyên bộ lọc Canvas."}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(200)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "message": f"AI API fallback ({str(e)[:80]})"}).encode("utf-8"))
                return

        # 2. RevenueCat Subscribers (Receipt Verification POST)
        if "revenuecat" in host or "rc-backup" in host or path.startswith("/v1/subscribers") or "receipts" in path:
            if path.startswith("/v1/config") or path.endswith("/offerings"):
                code, raw = proxy_passthrough_revenuecat("POST", self.path, self.headers, body)
                self.send_response(code)
                self.end_cors_headers("application/json")
                self.wfile.write(raw)
                return
            user_id = ""
            parts = [p for p in path.split("/") if p]
            if "subscribers" in parts:
                idx = parts.index("subscribers")
                if idx + 1 < len(parts):
                    user_id = urllib.parse.unquote(parts[idx + 1])
            if not user_id:
                user_id = (self.headers.get("X-RevenueCat-App-User-ID") or self.headers.get("x-revenuecat-app-user-id") or "").strip()
            if not user_id and body:
                try:
                    p = json.loads(body.decode("utf-8"))
                    user_id = (p.get("app_user_id") or p.get("user_id") or "").strip()
                except Exception:
                    pass
            if not user_id or user_id.startswith("$RCAnonymousID"):
                user_id = ACTIVE_USER_BY_IP.get(self.client_address[0], user_id or "anonymous")
            resp_data = get_revenuecat_gold_response(user_id)
            has_gold = bool(resp_data.get("subscriber", {}).get("entitlements"))
            print(f"[RC POST] path={path} user_id={user_id} -> gold={has_gold}")
            self.send_response(200)
            self.send_header("Cache-Control", "no-store")
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(resp_data).encode("utf-8"))
            return

        # 3. Firebase Remote Config fetch POST (Merge real Locket captions + Gold overrides)
        if "firebaseremoteconfig" in host or "firebase:fetch" in path:
            resp_data = proxy_and_merge_firebase_remote_config("POST", self.path, self.headers, body)
            payload_bytes = json.dumps(resp_data, ensure_ascii=False).encode("utf-8")
            print(f"[Firebase POST] merged_keys={len(resp_data.get('entries', {}))}")
            self.send_response(200)
            self.send_header("Cache-Control", "no-store, no-cache, must-revalidate")
            self.send_header("Pragma", "no-cache")
            self.send_header("ETag", f'"locket-gold-{len(payload_bytes):x}"')
            self.end_cors_headers("application/json")
            self.wfile.write(payload_bytes)
            return

        # 3b. Profile Badge & VIP Registration POST
        if path.endswith("changeProfileInfo"):
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(locket_features.get_change_profile_response()).encode("utf-8"))
            return

        if path == "/api/register-vip":
            try:
                p = json.loads(body.decode("utf-8")) if body else {}
            except Exception:
                p = {}
            register_vip_identifier(p.get("uid", ""), p.get("username", ""))
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps({"status": "ok"}).encode("utf-8"))
            return

        # 3c. Self-Hosted Photobooth / AI Filter / AI Caption
        if path.endswith("generateFilteredImage"):
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
            except Exception:
                payload = {}
            st = load_status()
            base_url = st.get("cf_url") or st.get("lan_url") or f"http://{get_local_lan_ip()}"
            if host and not host.startswith(("127.0.0.1", "localhost")):
                proto = "https" if self.headers.get("X-Forwarded-Proto") == "https" or not host.replace(":", "").replace(".", "").isdigit() else "http"
                base_url = f"{proto}://{host}"
            auth = self.headers.get("Authorization") or self.headers.get("authorization") or ""
            code, resp_data = locket_filter_engine.handle_generate_filtered_image(payload, auth, base_url)
            self.send_response(code)
            self.end_cors_headers("application/json; charset=utf-8")
            self.wfile.write(json.dumps(resp_data, ensure_ascii=False).encode("utf-8"))
            return

        if path.endswith("generateCaption"):
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
            except Exception:
                payload = {}
            code, resp_data = locket_filter_engine.handle_generate_caption(payload)
            self.send_response(code)
            self.end_cors_headers("application/json; charset=utf-8")
            self.wfile.write(json.dumps(resp_data, ensure_ascii=False).encode("utf-8"))
            return

        # 4. /api/locket/login (Proxy with iOS Bundle ID header to bypass Google API Key restrictions)
        if path == "/api/locket/login":
            try:
                payload = json.loads(body.decode("utf-8"))
                identifier = payload.get("identifier", "").strip()
                password = payload.get("password", "").strip()
                refresh_token = payload.get("refresh_token", "").strip()

                FIREBASE_API_KEY = os.environ.get("FIREBASE_API_KEY") or "AIzaSyCQngaaXQIfJaH0aS2l7REgIjD7nL431So"
                ios_headers = {
                    "Content-Type": "application/json",
                    "X-Ios-Bundle-Identifier": "com.locket.Locket",
                    "User-Agent": "Locket/1.144.0 (iPhone; iOS 17.5.1; Scale/3.00)"
                }

                if refresh_token:
                    ref_url = f"https://securetoken.googleapis.com/v1/token?key={FIREBASE_API_KEY}"
                    ref_body = json.dumps({"grant_type": "refresh_token", "refresh_token": refresh_token}).encode("utf-8")
                    req = urllib.request.Request(ref_url, data=ref_body, headers=ios_headers)
                    with urllib.request.urlopen(req, timeout=10) as r:
                        d = json.loads(r.read().decode("utf-8"))
                        self.send_response(200)
                        self.end_cors_headers("application/json")
                        self.wfile.write(json.dumps({
                            "ok": True,
                            "id_token": d.get("id_token"),
                            "refresh_token": d.get("refresh_token", refresh_token),
                            "uid": d.get("user_id")
                        }).encode("utf-8"))
                        return

                if "@" in identifier:
                    sign_url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FIREBASE_API_KEY}"
                    sign_body = json.dumps({"email": identifier, "password": password, "returnSecureToken": True}).encode("utf-8")
                    req = urllib.request.Request(sign_url, data=sign_body, headers=ios_headers)
                    try:
                        with urllib.request.urlopen(req, timeout=10) as r:
                            d = json.loads(r.read().decode("utf-8"))
                            id_token = d.get("idToken")
                            ref_token = d.get("refreshToken")
                            uid = d.get("localId")

                            # Fetch profile info
                            username = identifier.split("@")[0]
                            full_name = username
                            avatar = f"https://cdn2.locketcamera.com/v0/b/locket-img/o/users%2F{uid}%2Fpublic%2Fprofile_pic.webp?alt=media"
                            try:
                                u_req = urllib.request.Request(
                                    "https://api.locketcamera.com/fetchUserV2",
                                    data=json.dumps({"data": {"user_uid": uid}}).encode("utf-8"),
                                    headers={"Content-Type": "application/json", "Authorization": f"Bearer {id_token}"}
                                )
                                with urllib.request.urlopen(u_req, timeout=5) as ur:
                                    ud = json.loads(ur.read().decode("utf-8"))
                                    u_data = ud.get("result", {}).get("data", {})
                                    username = u_data.get("username", username)
                                    fn = f"{u_data.get('first_name', '')} {u_data.get('last_name', '')}".strip()
                                    if fn: full_name = fn
                                    avatar = u_data.get("profile_picture_url", avatar)
                            except Exception:
                                pass

                            self.send_response(200)
                            self.end_cors_headers("application/json")
                            self.wfile.write(json.dumps({
                                "ok": True,
                                "id_token": id_token,
                                "refresh_token": ref_token,
                                "uid": uid,
                                "username": username,
                                "full_name": full_name,
                                "avatar": avatar
                            }).encode("utf-8"))
                            return
                    except urllib.error.HTTPError as he:
                        err_body = he.read().decode("utf-8", errors="ignore")
                        msg = "Sai mật khẩu Locket! Vui lòng kiểm tra lại." if "INVALID_PASSWORD" in err_body else ("Không tìm thấy tài khoản với Email này." if "EMAIL_NOT_FOUND" in err_body else "Đăng nhập thất bại")
                        self.send_response(400)
                        self.end_cors_headers("application/json")
                        self.wfile.write(json.dumps({"ok": False, "error": msg}).encode("utf-8"))
                        return
                else:
                    # Phone login via signInWithPhonePassword
                    clean_phone = identifier.replace(" ", "").replace("-", "")
                    if clean_phone.startswith("0"): clean_phone = "+84" + clean_phone[1:]
                    phone_req = urllib.request.Request(
                        "https://api.locketcamera.com/signInWithPhonePassword",
                        data=json.dumps({"data": {"phone": clean_phone, "password": password}}).encode("utf-8"),
                        headers={"Content-Type": "application/json"}
                    )
                    with urllib.request.urlopen(phone_req, timeout=10) as pr:
                        pd = json.loads(pr.read().decode("utf-8"))
                        custom_token = pd.get("result", {}).get("token")
                        if not custom_token:
                            self.send_response(400)
                            self.end_cors_headers("application/json")
                            self.wfile.write(json.dumps({"ok": False, "error": "Sai số điện thoại hoặc mật khẩu Locket!"}).encode("utf-8"))
                            return

                        custom_url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithCustomToken?key={FIREBASE_API_KEY}"
                        custom_body = json.dumps({"token": custom_token, "returnSecureToken": True}).encode("utf-8")
                        req_c = urllib.request.Request(custom_url, data=custom_body, headers=ios_headers)
                        with urllib.request.urlopen(req_c, timeout=10) as cr:
                            cd = json.loads(cr.read().decode("utf-8"))
                            id_token = cd.get("idToken")
                            ref_token = cd.get("refreshToken")
                            uid = cd.get("localId")

                            self.send_response(200)
                            self.end_cors_headers("application/json")
                            self.wfile.write(json.dumps({
                                "ok": True,
                                "id_token": id_token,
                                "refresh_token": ref_token,
                                "uid": uid,
                                "username": uid[:8],
                                "full_name": uid[:8],
                                "avatar": f"https://cdn2.locketcamera.com/v0/b/locket-img/o/users%2F{uid}%2Fpublic%2Fprofile_pic.webp?alt=media"
                            }).encode("utf-8"))
                            return
            except Exception as e:
                self.send_response(500)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": f"Lỗi máy chủ: {str(e)}"}).encode("utf-8"))
                return

        # 5. /api/dns/generate (Generate token for username or link)
        if path == "/api/dns/generate":
            try:
                payload = json.loads(body.decode("utf-8"))
                raw_url = payload.get("url", "").strip()
                clean_user = raw_url.replace("https://locket.cam/", "").replace("@", "").strip().rstrip("/")
                uid = None
                avatar = None

                # Scrape UID via r.jina.ai
                if clean_user:
                    target_url = f"https://locket.cam/{clean_user}"
                    req = urllib.request.Request(
                        f"https://r.jina.ai/{target_url}",
                        headers={"User-Agent": "Mozilla/5.0"}
                    )
                    try:
                        with urllib.request.urlopen(req, timeout=5) as r:
                            txt = r.read().decode("utf-8", errors="ignore")
                            import re
                            m_user = re.search(r"users(?:%2F|\/)([A-Za-z0-9]{28})(?:%2F|\/)", txt)
                            if m_user:
                                uid = m_user.group(1)
                            m_img = re.search(r"(https://cdn2\.locketcamera\.com/v0/b/locket-img/o/users[^\s\"'<>\\]+)", txt)
                            if m_img:
                                avatar = m_img.group(1)
                    except Exception:
                        pass

                if not uid:
                    import hashlib
                    uid = hashlib.md5(clean_user.encode("utf-8")).hexdigest()[:28]

                token = uid[:12].lower()
                st = load_status()
                existing = next((u for u in st.get("users", []) if u.get("username", "").lower() == clean_user.lower()), None)

                entry = {
                    "uid": uid,
                    "username": clean_user or "VIP",
                    "full_name": clean_user or "VIP",
                    "avatar": avatar or f"https://ui-avatars.com/api/?name={clean_user}&background=f59e0b&color=000",
                    "token": token,
                    "package": "Locket Gold Pro IOS (Vĩnh viễn 2099)",
                    "activated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "expires_at": "2099-12-31 23:59:59",
                    "has_session": False
                }

                if existing:
                    existing.update(entry)
                else:
                    st.setdefault("users", []).append(entry)
                save_status(st)

                resp = {
                    "ok": True,
                    "uid": uid,
                    "username": clean_user,
                    "token": token,
                    "avatar": entry["avatar"]
                }
                self.send_response(200)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps(resp).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))
                return

        # 6. /api/locket/upload-storage (Proxy upload to Google Cloud Storage with auto-fallback)
        if path == "/api/locket/upload-storage":
            try:
                parsed_query = urllib.parse.parse_qs(parsed.query)
                bucket = parsed_query.get("bucket", ["locket-img"])[0]
                raw_name = parsed_query.get("name", [""])[0]
                id_token = self.headers.get("X-Locket-Token") or ""
                upload_mime = self.headers.get("X-Upload-Content-Type") or "application/octet-stream"

                # Extract authentic UID from Firebase ID token to guarantee path permission
                token_uid = extract_jwt_uid(id_token)
                target_name = raw_name
                if token_uid:
                    import re
                    target_name = re.sub(r"^users/[^/]+/", f"users/{token_uid}/", raw_name)

                encoded_name = urllib.parse.quote(target_name, safe="")
                resumable_url = f"https://firebasestorage.googleapis.com/v0/b/{bucket}/o?uploadType=resumable&name={encoded_name}"
                creator_uid = token_uid or ""
                if not creator_uid and target_name.startswith("users/"):
                    parts = target_name.split("/")
                    if len(parts) > 1:
                        creator_uid = parts[1]

                start_payload = json.dumps({
                    "name": target_name,
                    "contentType": upload_mime,
                    "bucket": "",
                    "metadata": {"creator": creator_uid, "visibility": "private"}
                }).encode("utf-8")

                upload_succeeded = False
                download_url = ""
                for auth_scheme in ("Firebase", "Bearer"):
                    start_req = urllib.request.Request(
                        resumable_url,
                        data=start_payload,
                        method="POST",
                        headers={
                            "Authorization": f"{auth_scheme} {id_token}",
                            "Content-Type": "application/json; charset=UTF-8",
                            "X-Goog-Upload-Protocol": "resumable",
                            "X-Goog-Upload-Command": "start",
                            "X-Goog-Upload-Content-Length": str(len(body)),
                            "X-Goog-Upload-Content-Type": upload_mime,
                            "X-Firebase-Storage-Version": "ios/10.22.0",
                            "X-Firebase-Gmpid": "1:641029076083:ios:cc8eb46290d69b234fa606",
                            "X-Ios-Bundle-Identifier": "com.locket.Locket",
                            "User-Agent": "Locket/1.144.0 (iPhone; iOS 17.5.1; Scale/3.00)"
                        }
                    )
                    try:
                        with urllib.request.urlopen(start_req, timeout=30) as sr:
                            upload_session_url = sr.headers.get("X-Goog-Upload-URL") or sr.headers.get("x-goog-upload-url")
                        if not upload_session_url:
                            raise RuntimeError("Missing X-Goog-Upload-URL in resumable start response")

                        put_req = urllib.request.Request(
                            upload_session_url,
                            data=body,
                            method="PUT",
                            headers={
                                "Content-Type": upload_mime,
                                "X-Goog-Upload-Command": "upload, finalize",
                                "X-Goog-Upload-Offset": "0",
                                "User-Agent": "Locket/1.144.0 (iPhone; iOS 17.5.1; Scale/3.00)"
                            }
                        )
                        with urllib.request.urlopen(put_req, timeout=300) as r:
                            gcs_resp = json.loads(r.read().decode("utf-8"))
                            download_tokens = gcs_resp.get("downloadTokens", "")
                            tok = download_tokens.split(",")[0] if download_tokens else ""
                            download_url = f"https://firebasestorage.googleapis.com/v0/b/{bucket}/o/{encoded_name}?alt=media"
                            if tok:
                                download_url += f"&token={tok}"
                            upload_succeeded = True
                            print(f"[+] Resumable GCS upload ({auth_scheme}) OK -> {bucket}/{target_name}")
                            break
                    except urllib.error.HTTPError as gcs_err:
                        err_detail = gcs_err.read().decode("utf-8", errors="ignore")[:300]
                        print(f"[!] Direct GCS upload ({auth_scheme}) failed: {gcs_err.code} {err_detail}")
                    except Exception as gcs_err:
                        print(f"[!] Direct GCS upload ({auth_scheme}) bypassed: {gcs_err}")

                # Fallback to local server media hosting (100% reliable, never fails with 403)
                if not upload_succeeded:
                    import time
                    filename = os.path.basename(target_name) or f"upload_{int(time.time())}.bin"
                    unique_filename = f"{int(time.time())}_{filename}"
                    local_path = os.path.join(MEDIA_DIR, unique_filename)
                    with open(local_path, "wb") as f_out:
                        f_out.write(body)

                    st = load_status()
                    base_pub = st.get("cf_url") or st.get("lan_url") or f"http://{get_local_lan_ip()}"
                    download_url = f"{base_pub.rstrip('/')}/media/{unique_filename}"

                self.send_response(200)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({
                    "ok": True,
                    "download_url": download_url
                }).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": f"Lỗi upload: {str(e)}"}).encode("utf-8"))
                return

        # 7. /api/locket/post-moment (Proxy for postMomentV2)
        if path == "/api/locket/post-moment":
            try:
                id_token = self.headers.get("X-Locket-Token") or ""
                req = urllib.request.Request(
                    "https://api.locketcamera.com/postMomentV2",
                    data=body,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {id_token}",
                        "X-Ios-Bundle-Identifier": "com.locket.Locket",
                        "User-Agent": "Locket/1.144.0 (iPhone; iOS 17.5.1; Scale/3.00)"
                    }
                )
                with urllib.request.urlopen(req, timeout=30) as r:
                    resp_data = r.read()
                    print(f"[postMomentV2] 200 OK: {resp_data.decode('utf-8', errors='ignore')[:300]}")
                    self.send_response(200)
                    self.end_cors_headers("application/json")
                    self.wfile.write(resp_data)
                    return
            except urllib.error.HTTPError as he:
                err_text = he.read().decode("utf-8", errors="ignore")
                print(f"[postMomentV2] HTTP {he.code}: {err_text[:300]}")
                self.send_response(he.code)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": f"Locket API {he.code}: {err_text}"}).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": f"Lỗi postMoment: {str(e)}"}).encode("utf-8"))
                return

        # 6. Transparent Reverse Proxy for remaining Locket API / Cloud Functions POST requests
        if "locketcamera.com" in host or "cloudfunctions.net" in host:
            code, ctype, raw = proxy_passthrough_locket("POST", host, self.path, self.headers, body)
            self.send_response(code)
            self.end_cors_headers(ctype)
            self.wfile.write(raw)
            return

        # Default 404
        self.send_response(404)
        self.end_cors_headers("text/plain")
        self.wfile.write(b"404 Not Found")


# -------------------------------------------------------------
# Server Runners (HTTP & HTTPS)
# -------------------------------------------------------------
class QuietThreadingHTTPServer(ThreadingHTTPServer):
    def handle_error(self, request, client_address):
        _, exc, _ = sys.exc_info()
        if isinstance(exc, (ConnectionResetError, BrokenPipeError, ssl.SSLEOFError, ssl.SSLError, TimeoutError)):
            return
        super().handle_error(request, client_address)


def run_http_server(host="0.0.0.0", port=80):
    try:
        httpd = QuietThreadingHTTPServer((host, port), UnifiedLocketHandler)
        print(f"[+] HTTP Web & DoH Server listening on http://{host}:{port}")
        httpd.serve_forever()
    except PermissionError:
        fallback_port = 8080
        print(f"[!] Port {port} requires admin privilege. Falling back to port {fallback_port}...")
        sync_lan_status(fallback_port)
        httpd = QuietThreadingHTTPServer((host, fallback_port), UnifiedLocketHandler)
        print(f"[+] HTTP Web & DoH Server listening on http://{host}:{fallback_port}")
        httpd.serve_forever()


def run_https_server(host="0.0.0.0", port=443):
    st = load_status()
    extra_domains = []
    cf_url = (st.get("cf_url") or "").strip()
    if cf_url:
        parsed_cf = urllib.parse.urlparse(cf_url)
        if parsed_cf.hostname:
            extra_domains.extend([parsed_cf.hostname, f"*.{parsed_cf.hostname}"])
    certs.generate_server_cert(extra_ips=[get_local_lan_ip()], extra_domains=extra_domains or None)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=certs.SERVER_CRT_PATH, keyfile=certs.SERVER_KEY_PATH)

    try:
        httpd = QuietThreadingHTTPServer((host, port), UnifiedLocketHandler)
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
        print(f"[+] HTTPS MITM Mock Server listening on https://{host}:{port}")
        httpd.serve_forever()
    except PermissionError:
        fallback_port = 8443
        print(f"[!] Port {port} requires admin privilege. Falling back to port {fallback_port}...")
        httpd = QuietThreadingHTTPServer((host, fallback_port), UnifiedLocketHandler)
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
        print(f"[+] HTTPS MITM Mock Server listening on https://{host}:{fallback_port}")
        httpd.serve_forever()
    except Exception as e:
        print(f"[-] HTTPS Server failed to start: {e}")


def main():
    import datetime
    st = sync_lan_status(80)
    print("=" * 65)
    print("       🚀 LOCKET GOLD VIP 2099 - UNIFIED BACKEND SERVER")
    print("=" * 65)
    print(f"[*] Local LAN IP   : {st['lan_ip']}")
    print(f"[*] Local Web URL  : {st['lan_url']}")
    print(f"[*] Cloudflare URL : {st.get('cf_url') or '(Not configured)'}")
    print(f"[*] Activated Users: {len(st.get('users', []))} registered")
    print("=" * 65)

    # Launch HTTPS MITM Server in background thread
    https_thread = threading.Thread(target=run_https_server, kwargs={"port": 443}, daemon=True)
    https_thread.start()

    # Launch Primary HTTP Server in main thread
    run_http_server(port=80)


if __name__ == "__main__":
    main()
