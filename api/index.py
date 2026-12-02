"""
api/index.py - Vercel Serverless Function entry point
Provides full DoH, RevenueCat & Firebase Remote Config mock API,
Locket Auth Proxy, and dynamic .mobileconfig generation on Vercel.
"""

import os
import sys
import json
import base64
import socket
import datetime
import urllib.request
import urllib.parse
from http.server import BaseHTTPRequestHandler

# Add root directory to sys.path so it can import certs if bundled
ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

try:
    import certs
except Exception:
    certs = None

import locket_features
import locket_filter_engine

FALLBACK_CA_DER_B64 = (
    "MIIDejCCAmKgAwIBAgIJAPs4V/Q5JaaQMA0GCSqGSIb3DQEBCwUAMEoxCzAJBgNVBAYTAlVT"
    "MR0wGwYDVQQKDBRMb2NrZXQgR29sZCBVbmxvY2tlcjEcMBoGA1UEAwwTTG9ja2V0IEdvbGQg"
    "Um9vdCBDQTAeFw0yNjEwMTkwNjU4MDJaFw0zNjEwMTYwNjU4MDJaMEoxCzAJBgNVBAYTAlVT"
    "MR0wGwYDVQQKDBRMb2NrZXQgR29sZCBVbmxvY2tlcjEcMBoGA1UEAwwTTG9ja2V0IEdvbGQg"
    "Um9vdCBDQTCCASIwDQYJKoZIhvcNAQEBBQADggEPADCCAQoCggEBAKDRQdnLjyznevdF+p8c"
    "zU7BiK+V3AlNV0kdijJ1guFtAWR8H4Gp/n9bYDReYgG1T1wULP/Ycin6jmEJgyHj7+Sdf+aW"
    "bdbSH9sJ88eNUSKBkQj7pM1FEzmtpn2sYYRBlpHyPq+DSN7F1SIxQjLxkcn/o2R4TBub/yAG"
    "ie8t0wUiplU3ERVPdOXXxp4zyVCUgsNqlPpPbu9bWvAPj/esglBfXsoxGs+RVWSpRBIZCu1q"
    "Uh/M42+pfiHMBnbtEHV2b3UPp9nrMG0jQfgILSGeBNYen1zp/kbQrn1yDExPL/JYTJrvUxLr"
    "DT2F6eTHE4mM64MrlcIWrM5VPr3jZ1gliW0CAwEAAaNjMGEwHQYDVR0OBBYEFAYsC40T2bhG"
    "a93UwuIsCKQJpuolMB8GA1UdIwQYMBaAFAYsC40T2bhGa93UwuIsCKQJpuolMA8GA1UdEwEB"
    "/wQFMAMBAf8wDgYDVR0PAQH/BAQDAgGGMA0GCSqGSIb3DQEBCwUAA4IBAQASWfR8qZg2r0cW"
    "CQZ3BAKz05QQyU4s3mkb5VRWSDjCzwZjB6vzSZpa0uBzHK78iqDsBO5B6nYLGW/KByf9JTAS"
    "LVUv5biOCiuJ8feFyLIijbmQo2ZrUFCxc9W9fl66VC5CuCTLwMxzVqLPe0TppTSHTjhIKJAt"
    "vOKyn4z8AmRKuaYZmQ4jWUH+VTp6RLmWnXe3Q0XshC/sDuBUA4TIYKq/7XlPGHWKqGE0EILX"
    "OQ8honADNhMTM8DWBrFbgqOU5b0l/xWZuilmEHnXc2yO9d1/74DTbxgSlpC6OtwOg1wQR1xN"
    "4hA1mLUu3kdnJRBTMZ0TaoEqTMWcF8QRHfLXal81"
)


def get_safe_ca_der_base64():
    """Reads CA cert without writing to Vercel's read-only filesystem."""
    ca_crt_path = os.path.join(ROOT_DIR, "certs", "ca.crt")
    if os.path.exists(ca_crt_path):
        try:
            from cryptography import x509
            from cryptography.hazmat.primitives import serialization
            with open(ca_crt_path, "rb") as f:
                ca_cert = x509.load_pem_x509_certificate(f.read())
            return base64.b64encode(ca_cert.public_bytes(serialization.Encoding.DER)).decode("ascii")
        except Exception:
            pass
    if certs is not None:
        try:
            return certs.get_ca_der_base64()
        except Exception:
            pass
    return FALLBACK_CA_DER_B64

TARGET_SPOOF_DOMAINS = [
    "api.revenuecat.com",
    "firebaseremoteconfig.googleapis.com"
]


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


def parse_dns_query_name(packet):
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


def build_spoofed_dns_response(query_packet, spoof_ip="127.0.0.1"):
    tx_id = query_packet[:2]
    flags = b"\x81\x80"
    qdcount = query_packet[4:6]
    nscount = b"\x00\x00"
    arcount = b"\x00\x00"

    pos = 12
    qtype = 1
    while pos < len(query_packet):
        l = query_packet[pos]
        if l == 0:
            if pos + 3 <= len(query_packet):
                qtype = int.from_bytes(query_packet[pos + 1:pos + 3], "big")
            pos += 5
            break
        pos += 1 + l
    question = query_packet[12:pos]

    if qtype != 1:
        return tx_id + flags + qdcount + b"\x00\x00" + nscount + arcount + question

    ancount = b"\x00\x01"
    answer = (
        b"\xc0\x0c"
        b"\x00\x01"
        b"\x00\x01"
        b"\x00\x00\x00\x3c"
        b"\x00\x04" + socket.inet_aton(spoof_ip)
    )
    return tx_id + flags + qdcount + ancount + nscount + arcount + question + answer


def forward_dns_upstream(query_packet, upstream_ip="1.1.1.1", upstream_port=53):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.settimeout(2.5)
    try:
        s.sendto(query_packet, (upstream_ip, upstream_port))
        resp, _ = s.recvfrom(4096)
        return resp
    except Exception:
        return None
    finally:
        s.close()


def handle_doh_packet(query_packet, host_ip="127.0.0.1"):
    qname = parse_dns_query_name(query_packet)
    for target in TARGET_SPOOF_DOMAINS:
        if qname == target or qname.endswith("." + target):
            return build_spoofed_dns_response(query_packet, host_ip)
    upstream = forward_dns_upstream(query_packet)
    if upstream:
        return upstream
    return build_spoofed_dns_response(query_packet, "0.0.0.0")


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
    <string>Cau hinh Locket Gold VIP by Dai Duong - @{display_tag}</string>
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
                    <string>firebaseremoteconfig.googleapis.com</string>
                </array>
            </dict>
        </dict>
    </array>
</dict>
</plist>"""


def get_revenuecat_gold_response(app_user_id="anonymous"):
    return locket_features.get_full_revenuecat_gold_response(app_user_id)


def get_firebase_remote_config_response(widget_frame_url=None):
    return locket_features.get_full_firebase_remote_config(widget_frame_url)


def get_vip_identifiers():
    status_file = os.path.join(ROOT_DIR, "status.json")
    ids = set()
    if os.path.exists(status_file):
        try:
            with open(status_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            for u in data.get("users", []):
                if isinstance(u, dict):
                    for k in ("uid", "username"):
                        v = str(u.get(k) or "").strip()
                        if v:
                            ids.add(v)
            for v in data.get("vip_identifiers", []):
                if isinstance(v, str) and v.strip():
                    ids.add(v.strip())
        except Exception:
            pass
    return sorted(ids)


class handler(BaseHTTPRequestHandler):

    def end_cors_headers(self, content_type="application/json"):
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS, PUT")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def do_OPTIONS(self):
        self.send_response(200)
        self.end_cors_headers("text/plain")

    def _resolve_request(self):
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        raw_path = query.pop("__path", [None])[0] or self.headers.get("X-Matched-Path") or parsed.path
        path = urllib.parse.urlparse(raw_path).path
        host = (self.headers.get("Host") or "").lower()
        return path, query, host

    def do_GET(self):
        path, query, host = self._resolve_request()

        # DoH endpoint
        if path.startswith("/dns-query"):
            dns_b64 = query.get("dns", [""])[0]
            if dns_b64:
                pad = len(dns_b64) % 4
                if pad:
                    dns_b64 += "=" * (4 - pad)
                query_packet = base64.urlsafe_b64decode(dns_b64)
                dns_resp = handle_doh_packet(query_packet, "127.0.0.1")
                self.send_response(200)
                self.end_cors_headers("application/dns-message")
                self.wfile.write(dns_resp)
                return

        # RevenueCat Subscriber Mock
        if "revenuecat" in host or path.startswith("/v1/subscribers"):
            user_id = path.split("/")[-1] or "anonymous"
            resp_data = get_revenuecat_gold_response(user_id)
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(resp_data).encode("utf-8"))
            return

        # Firebase Remote Config Mock
        if "firebaseremoteconfig" in host or "firebase:fetch" in path:
            resp_data = get_firebase_remote_config_response()
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(resp_data).encode("utf-8"))
            return

        if path.endswith("changeProfileInfo"):
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(locket_features.get_change_profile_response()).encode("utf-8"))
            return

        if path == "/api/register-vip":
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps({"status": "ok"}).encode("utf-8"))
            return

        # MobileConfig Profile generator
        if path == "/locket_gold.mobileconfig":
            token = query.get("token", ["vip"])[0]
            username = query.get("username", ["VIP"])[0]
            base_url = f"https://{self.headers.get('Host') or 'locket-gold.vercel.app'}"
            ca_b64 = get_safe_ca_der_base64()
            xml = build_mobileconfig_xml(username, token, base_url, ca_b64)

            self.send_response(200)
            self.send_header("Content-Type", "application/x-apple-aspen-config")
            self.send_header("Content-Disposition", f'attachment; filename="LocketGold_{username}.mobileconfig"')
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(xml.encode("utf-8"))
            return

        # API /api/users
        if path == "/api/users":
            status_file = os.path.join(ROOT_DIR, "status.json")
            data = {"ok": True, "users": []}
            if os.path.exists(status_file):
                try:
                    with open(status_file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                except Exception:
                    pass
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(data, ensure_ascii=False).encode("utf-8"))
            return

        if path == "/api/vip-users":
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps({"identifiers": get_vip_identifiers()}, ensure_ascii=False).encode("utf-8"))
            return

        if path == "/api/register-vip":
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps({"status": "ok"}).encode("utf-8"))
            return

        if path.endswith("generateFilteredImage"):
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
            except Exception:
                payload = {}
            base_url = f"https://{host}" if host else "https://locket-gold.vercel.app"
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

        if path.endswith("changeProfileInfo"):
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(locket_features.get_change_profile_response()).encode("utf-8"))
            return

        if path in ("/locket_gold.module", "/locket_gold.sgmodule"):
            base_url = f"https://{host}" if host else "https://locket-gold.vercel.app"
            widget_frame = query.get("widget_frame", [""])[0]
            all_friends = query.get("all_friends", ["false"])[0].lower() == "true"
            content = locket_features.generate_shadowrocket_module(base_url, widget_frame, all_friends)
            ext = "sgmodule" if path.endswith(".sgmodule") else "module"
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Disposition", f'inline; filename="LocketGold_VIP.{ext}"')
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(content.encode("utf-8"))
            return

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

        if path.startswith("/js/"):
            script_name = os.path.basename(path)
            base_url = f"https://{host}" if host else "https://locket-gold.vercel.app"
            widget_frame = query.get("widget_frame", [""])[0]
            all_friends = query.get("all_friends", ["false"])[0].lower() == "true"
            js_code = locket_features.generate_js_script(
                script_name, base_url, widget_frame, all_friends, get_vip_identifiers()
            )
            if js_code is not None:
                self.send_response(200)
                self.end_cors_headers("application/javascript; charset=utf-8")
                self.wfile.write(js_code.encode("utf-8"))
                return

        # Static fallback if Vercel routes root/static paths to function
        static_map = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/style.css": ("style.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "application/javascript; charset=utf-8"),
            "/admin": ("admin.html", "text/html; charset=utf-8"),
            "/admin.html": ("admin.html", "text/html; charset=utf-8"),
            "/status.json": ("status.json", "application/json; charset=utf-8"),
        }
        if path in static_map:
            fname, ctype = static_map[path]
            fpath = os.path.join(ROOT_DIR, fname)
            if os.path.exists(fpath):
                with open(fpath, "rb") as sf:
                    content = sf.read()
                self.send_response(200)
                self.end_cors_headers(ctype)
                self.wfile.write(content)
                return

        self.send_response(404)
        self.end_cors_headers("text/plain")
        self.wfile.write(b"404 Not Found")

    def do_POST(self):
        path, _, host = self._resolve_request()
        content_len = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(content_len) if content_len > 0 else b""

        # DoH POST
        if path.startswith("/dns-query"):
            dns_resp = handle_doh_packet(body, "127.0.0.1")
            self.send_response(200)
            self.end_cors_headers("application/dns-message")
            self.wfile.write(dns_resp)
            return

        # RevenueCat Subscriber Receipt Mock
        if "revenuecat" in host or path.startswith("/v1/subscribers") or "receipts" in path:
            resp_data = get_revenuecat_gold_response("app_store_verified")
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(resp_data).encode("utf-8"))
            return

        # Firebase Remote Config Mock
        if "firebaseremoteconfig" in host or "firebase:fetch" in path:
            resp_data = get_firebase_remote_config_response()
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(resp_data).encode("utf-8"))
            return

        if path.endswith("changeProfileInfo"):
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps(locket_features.get_change_profile_response()).encode("utf-8"))
            return

        if path == "/api/register-vip":
            self.send_response(200)
            self.end_cors_headers("application/json")
            self.wfile.write(json.dumps({"status": "ok"}).encode("utf-8"))
            return

        if path.endswith("generateFilteredImage"):
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
            except Exception:
                payload = {}
            base_url = f"https://{host}" if host else "https://locket-gold.vercel.app"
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

        # /api/ai/filter - AI Filter Render Endpoint (uses AI_FILTER_API_KEY)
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
                prompt_txt = f"Apply {style} artistic photography filter while preserving the person and frame."
                gem_url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-image:generateContent"
                gem_body = json.dumps({
                    "contents": [{"parts": [{"text": prompt_txt}, {"inlineData": {"mimeType": "image/jpeg", "data": img_b64}}]}]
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
                self.send_response(200)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps(
                    {"ok": True, "image_b64": out_b64, "mime_type": out_mime} if out_b64
                    else {"ok": False, "message": "Model không trả về ảnh, giữ nguyên bộ lọc Canvas."}
                ).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(200)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "message": f"AI API fallback ({str(e)[:80]})"}).encode("utf-8"))
                return

        # /api/activate - Compute and return license expiration
        if path == "/api/activate":
            try:
                payload = json.loads(body.decode("utf-8")) if body else {}
                uid = (payload.get("uid") or "").strip()
                username = (payload.get("username") or "").strip()
                plan_key = (payload.get("plan") or "lifetime").strip()
                now = datetime.datetime.now(datetime.timezone.utc)
                if plan_key == "free_3d":
                    exp = now + datetime.timedelta(days=3)
                    pkg = "Locket Gold (Dùng thử 3 ngày)"
                elif plan_key == "1_year":
                    exp = now + datetime.timedelta(days=365)
                    pkg = "Locket Gold Pro (1 Năm)"
                else:
                    exp = datetime.datetime(9999, 1, 1, 0, 0, 0, tzinfo=datetime.timezone.utc)
                    pkg = "Locket Gold Pro (Vĩnh viễn 01/01/9999)"
                entry = {
                    "uid": uid,
                    "username": username,
                    "full_name": payload.get("full_name") or username,
                    "avatar": payload.get("avatar") or "",
                    "token": (payload.get("token") or uid[:12]).lower(),
                    "plan": plan_key,
                    "package": pkg,
                    "activated_at": now.strftime("%Y-%m-%d %H:%M:%S"),
                    "expires_at": exp.strftime("%Y-%m-%d %H:%M:%S"),
                    "expires_iso": exp.strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
                self.send_response(200)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": True, "user": entry}, ensure_ascii=False).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))
                return

        # /api/dns/generate - Resolve Locket username/link to UID & token
        if path == "/api/dns/generate":
            try:
                import re
                payload = json.loads(body.decode("utf-8")) if body else {}
                raw_url = (payload.get("url") or "").strip()
                clean = raw_url.replace("https://locket.cam/", "").replace("http://locket.cam/", "").replace("@", "").strip().strip("/")
                if "/" in clean:
                    clean = clean.split("/")[-1]
                if not clean:
                    self.send_response(400)
                    self.end_cors_headers("application/json")
                    self.wfile.write(json.dumps({"ok": False, "error": "Thiếu username Locket"}).encode("utf-8"))
                    return

                uid = clean if re.fullmatch(r"[A-Za-z0-9]{28}", clean) else None
                avatar = ""
                if not uid:
                    req = urllib.request.Request(
                        f"https://r.jina.ai/https://locket.cam/{urllib.parse.quote(clean)}",
                        headers={"User-Agent": "Mozilla/5.0"}
                    )
                    with urllib.request.urlopen(req, timeout=6) as r:
                        txt = r.read().decode("utf-8", errors="ignore")
                    m_u = re.search(r"users(?:%2F|/)([A-Za-z0-9]{28})(?:%2F|/)", txt)
                    if m_u:
                        uid = m_u.group(1)
                    m_img = re.search(r"(https://cdn2\.locketcamera\.com/v0/b/locket-img/o/users[^\s)\"'<>\\]+)", txt)
                    if m_img:
                        avatar = m_img.group(1)

                if not uid:
                    self.send_response(404)
                    self.end_cors_headers("application/json")
                    self.wfile.write(json.dumps({"ok": False, "error": f"Không tìm thấy UID cho '{raw_url}'"}).encode("utf-8"))
                    return

                tok = uid[:12].lower()
                if not avatar:
                    avatar = f"https://cdn2.locketcamera.com/v0/b/locket-img/o/users%2F{uid}%2Fpublic%2Fprofile_pic.webp?alt=media"
                self.send_response(200)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({
                    "ok": True,
                    "uid": uid,
                    "username": clean,
                    "full_name": clean,
                    "avatar": avatar,
                    "token": tok
                }, ensure_ascii=False).encode("utf-8"))
                return
            except Exception as e:
                self.send_response(500)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))
                return

        # /api/locket/login Proxy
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
                    with urllib.request.urlopen(req, timeout=10) as r:
                        d = json.loads(r.read().decode("utf-8"))
                        self.send_response(200)
                        self.end_cors_headers("application/json")
                        self.wfile.write(json.dumps({
                            "ok": True,
                            "id_token": d.get("idToken"),
                            "refresh_token": d.get("refreshToken"),
                            "uid": d.get("localId"),
                            "username": identifier.split("@")[0],
                            "full_name": identifier.split("@")[0]
                        }).encode("utf-8"))
                        return
                else:
                    clean_phone = identifier.replace(" ", "").replace("-", "")
                    if clean_phone.startswith("0"):
                        clean_phone = "+84" + clean_phone[1:]
                    phone_req = urllib.request.Request(
                        "https://api.locketcamera.com/signInWithPhonePassword",
                        data=json.dumps({"data": {"phone": clean_phone, "password": password}}).encode("utf-8"),
                        headers={"Content-Type": "application/json"}
                    )
                    with urllib.request.urlopen(phone_req, timeout=10) as pr:
                        pd = json.loads(pr.read().decode("utf-8"))
                        custom_token = pd.get("result", {}).get("token")
                        custom_url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithCustomToken?key={FIREBASE_API_KEY}"
                        custom_body = json.dumps({"token": custom_token, "returnSecureToken": True}).encode("utf-8")
                        req_c = urllib.request.Request(custom_url, data=custom_body, headers=ios_headers)
                        with urllib.request.urlopen(req_c, timeout=10) as cr:
                            cd = json.loads(cr.read().decode("utf-8"))
                            self.send_response(200)
                            self.end_cors_headers("application/json")
                            self.wfile.write(json.dumps({
                                "ok": True,
                                "id_token": cd.get("idToken"),
                                "refresh_token": cd.get("refreshToken"),
                                "uid": cd.get("localId")
                            }).encode("utf-8"))
                            return
            except Exception as e:
                self.send_response(400)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))
                return

        # /api/locket/upload-storage
        if path == "/api/locket/upload-storage":
            try:
                parsed_query = urllib.parse.parse_qs(parsed.query)
                bucket = parsed_query.get("bucket", ["locket-img"])[0]
                raw_name = parsed_query.get("name", [""])[0]
                id_token = self.headers.get("X-Locket-Token") or ""
                upload_mime = self.headers.get("X-Upload-Content-Type") or "application/octet-stream"

                token_uid = extract_jwt_uid(id_token)
                target_name = raw_name
                if token_uid:
                    import re
                    target_name = re.sub(r"^users/[^/]+/", f"users/{token_uid}/", raw_name)

                encoded_name = urllib.parse.quote(target_name, safe="")
                gcs_url = f"https://firebasestorage.googleapis.com/v0/b/{bucket}/o?name={encoded_name}"
                req = urllib.request.Request(
                    gcs_url,
                    data=body,
                    headers={
                        "Authorization": f"Bearer {id_token}",
                        "Content-Type": upload_mime,
                        "X-Ios-Bundle-Identifier": "com.locket.Locket",
                        "User-Agent": "Locket/1.144.0 (iPhone; iOS 17.5.1; Scale/3.00)"
                    }
                )
                with urllib.request.urlopen(req, timeout=30) as r:
                    gcs_resp = json.loads(r.read().decode("utf-8"))
                    tok = (gcs_resp.get("downloadTokens") or "").split(",")[0]
                    download_url = f"https://firebasestorage.googleapis.com/v0/b/{bucket}/o/{encoded_name}?alt=media"
                    if tok:
                        download_url += f"&token={tok}"
                    self.send_response(200)
                    self.end_cors_headers("application/json")
                    self.wfile.write(json.dumps({"ok": True, "download_url": download_url}).encode("utf-8"))
                    return
            except Exception as e:
                self.send_response(500)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": f"Lỗi upload: {str(e)}"}).encode("utf-8"))
                return

        # /api/locket/post-moment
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
                with urllib.request.urlopen(req, timeout=15) as r:
                    resp_data = r.read()
                    self.send_response(200)
                    self.end_cors_headers("application/json")
                    self.wfile.write(resp_data)
                    return
            except Exception as e:
                self.send_response(500)
                self.end_cors_headers("application/json")
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))
                return

        self.send_response(404)
        self.end_cors_headers("text/plain")
        self.wfile.write(b"404 Not Found")
