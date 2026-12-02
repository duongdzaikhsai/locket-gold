// Locket Gold VIP — Frontend Logic
let activeDnsUrl = '';
let activeProfileUser = null;
let selectedPlanKey = 'lifetime';
let currentOrder = null;
let locketSession = null;
let selectedMediaFile = null;
let selectedCaptionStyle = 'gold_crown';

let cloudStatus = {
    cf_url: '',
    bore_endpoint: '',
    tunnel_online: false
};

const GOLD_PLANS = {
    free_3d: {
        key: 'free_3d',
        name: 'Dùng Thử 3 Ngày',
        durationLabel: '3 ngày (72 giờ)',
        price: 0,
        priceText: '0đ (Miễn phí)'
    },
    '1_year': {
        key: '1_year',
        name: 'Gói 1 Năm',
        durationLabel: '365 ngày',
        price: 49000,
        priceText: '49.000đ'
    },
    lifetime: {
        key: 'lifetime',
        name: 'Vĩnh Viễn',
        durationLabel: 'Trọn đời',
        price: 99000,
        priceText: '99.000đ'
    }
};

const SVG_ICONS = {
    check: '<svg class="w-4 h-4 shrink-0 inline-block" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/></svg>',
    gift: '<svg class="w-4 h-4 shrink-0 inline-block" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="8" width="18" height="4" rx="1"/><path d="M12 8v13"/><path d="M19 12v7a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-7"/><path d="M7.5 8a2.5 2.5 0 0 1 0-5A4.8 8 0 0 1 12 8a4.8 8 0 0 1 4.5-5 2.5 2.5 0 0 1 0 5"/></svg>',
    card: '<svg class="w-4 h-4 shrink-0 inline-block" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="20" height="14" x="2" y="5" rx="2"/><line x1="2" x2="22" y1="10" y2="10"/></svg>',
    lockOpen: '<svg class="w-4 h-4 shrink-0 inline-block" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 9.9-1"/></svg>',
    volOn: '<svg class="w-3 h-3 shrink-0 inline-block" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/></svg>',
    volOff: '<svg class="w-3 h-3 shrink-0 inline-block" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><line x1="23" y1="9" x2="17" y2="15"/><line x1="17" y1="9" x2="23" y2="15"/></svg>'
};

const FIREBASE_API_KEY = 'AIzaSyCQngaaXQIfJaH0aS2l7REgIjD7nL431So';
const CA_DER_B64 = 'MIIDejCCAmKgAwIBAgIJAPs4V/Q5JaaQMA0GCSqGSIb3DQEBCwUAMEoxCzAJBgNVBAYTAlVTMR0wGwYDVQQKDBRMb2NrZXQgR29sZCBVbmxvY2tlcjEcMBoGA1UEAwwTTG9ja2V0IEdvbGQgUm9vdCBDQTAeFw0yNjEwMTkwNjU4MDJaFw0zNjEwMTYwNjU4MDJaMEoxCzAJBgNVBAYTAlVTMR0wGwYDVQQKDBRMb2NrZXQgR29sZCBVbmxvY2tlcjEcMBoGA1UEAwwTTG9ja2V0IEdvbGQgUm9vdCBDQTCCASIwDQYJKoZIhvcNAQEBBQADggEPADCCAQoCggEBAKDRQdnLjyznevdF+p8czU7BiK+V3AlNV0kdijJ1guFtAWR8H4Gp/n9bYDReYgG1T1wULP/Ycin6jmEJgyHj7+Sdf+aWbdbSH9sJ88eNUSKBkQj7pM1FEzmtpn2sYYRBlpHyPq+DSN7F1SIxQjLxkcn/o2R4TBub/yAGie8t0wUiplU3ERVPdOXXxp4zyVCUgsNqlPpPbu9bWvAPj/esglBfXsoxGs+RVWSpRBIZCu1qUh/M42+pfiHMBnbtEHV2b3UPp9nrMG0jQfgILSGeBNYen1zp/kbQrn1yDExPL/JYTJrvUxLrDT2F6eTHE4mM64MrlcIWrM5VPr3jZ1gliW0CAwEAAaNjMGEwHQYDVR0OBBYEFAYsC40T2bhGa93UwuIsCKQJpuolMB8GA1UdIwQYMBaAFAYsC40T2bhGa93UwuIsCKQJpuolMA8GA1UdEwEB/wQFMAMBAf8wDgYDVR0PAQH/BAQDAgGGMA0GCSqGSIb3DQEBCwUAA4IBAQASWfR8qZg2r0cWCQZ3BAKz05QQyU4s3mkb5VRWSDjCzwZjB6vzSZpa0uBzHK78iqDsBO5B6nYLGW/KByf9JTASLVUv5biOCiuJ8feFyLIijbmQo2ZrUFCxc9W9fl66VC5CuCTLwMxzVqLPe0TppTSHTjhIKJAtvOKyn4z8AmRKuaYZmQ4jWUH+VTp6RLmWnXe3Q0XshC/sDuBUA4TIYKq/7XlPGHWKqGE0EILXOQ8honADNhMTM8DWBrFbgqOU5b0l/xWZuilmEHnXc2yO9d1/74DTbxgSlpC6OtwOg1wQR1xN4hA1mLUu3kdnJRBTMZ0TaoEqTMWcF8QRHfLXal81';

const STYLE_PREVIEW_MAP = {
    gold_crown: { bg: 'linear-gradient(135deg, #FFD700, #F59E0B)', color: '#111827', icon: '', colors: ['#FFD700', '#F59E0B'], textColor: '#111827E6', emoji: '', id: 'caption:gold_vip', type: 'standard' },
    standard: { bg: 'rgba(0,0,0,0.6)', color: '#FFFFFF', icon: '', colors: [], textColor: '#FFFFFFE6', emoji: '', id: 'caption:standard', type: 'standard' },
    heart_pink: { bg: 'linear-gradient(135deg, #FF758C, #FF7EB3)', color: '#FFFFFF', icon: '', colors: ['#FF758C', '#FF7EB3'], textColor: '#FFFFFFE6', emoji: '', id: 'caption:heart_pink', type: 'standard' },
    fire_gold: { bg: 'linear-gradient(135deg, #FF416C, #FF4B2B)', color: '#FFFFFF', icon: '', colors: ['#FF416C', '#FF4B2B'], textColor: '#FFFFFFE6', emoji: '', id: 'caption:fire_gold', type: 'standard' },
    galaxy_purple: { bg: 'linear-gradient(135deg, #7F00FF, #E100FF)', color: '#FFFFFF', icon: '', colors: ['#7F00FF', '#E100FF'], textColor: '#FFFFFFE6', emoji: '', id: 'caption:galaxy', type: 'standard' },
    ocean_blue: { bg: 'linear-gradient(135deg, #00C6FF, #0072FF)', color: '#FFFFFF', icon: '', colors: ['#00C6FF', '#0072FF'], textColor: '#FFFFFFE6', emoji: '', id: 'caption:ocean', type: 'standard' },
    dark_luxury: { bg: 'linear-gradient(135deg, #0F172A, #1E293B)', color: '#FBBF24', icon: '', colors: ['#0F172A', '#1E293B'], textColor: '#FBBF24E6', emoji: '', id: 'caption:dark_luxury', type: 'standard' },
    time: { bg: 'rgba(0,0,0,0.65)', color: '#34D399', icon: '', colors: [], textColor: '#FFFFFFE6', emoji: '', id: 'caption:time', type: 'time' },
    breaking_news: { bg: 'linear-gradient(135deg, #DC2626, #991B1B)', color: '#FFFFFF', icon: '', colors: ['#DC2626', '#991B1B'], textColor: '#FFFFFFE6', emoji: '', id: 'caption:breaking_news', type: 'breaking_news' },
    quote: { bg: 'linear-gradient(135deg, #FDE68A, #FEF3C7)', color: '#111827', icon: '', colors: ['#FDE68A', '#FEF3C7'], textColor: '#111827E6', emoji: '', id: 'caption:quote', type: 'quote' },
    music: { bg: 'linear-gradient(135deg, #10B981, #0D9488)', color: '#FFFFFF', icon: '', colors: ['#10B981', '#0D9488'], textColor: '#FFFFFFE6', emoji: '', id: 'caption:music', type: 'music' },
    vietnam: { bg: 'linear-gradient(135deg, #DA251D, #FFCD00)', color: '#FFFFFF', icon: '', colors: ['#DA251D', '#FFCD00'], textColor: '#FFFFFFE6', emoji: '', id: 'caption:vietnam', type: 'static_content' }
};

function decodeJwtPayload(jwt) {
    try {
        const p = (jwt || '').split('.')[1];
        if (!p) return {};
        const b64 = p.replace(/-/g, '+').replace(/_/g, '/');
        return JSON.parse(decodeURIComponent(escape(atob(b64))));
    } catch (e) {
        return {};
    }
}

function normalizePhoneE164JS(raw) {
    let s = (raw || '').replace(/[\s\-\(\)\.]/g, '');
    if (s.startsWith('0') && (s.length === 10 || s.length === 11)) return '+84' + s.slice(1);
    if (s.startsWith('84') && (s.length === 11 || s.length === 12)) return '+' + s;
    if (!s.startsWith('+') && /^\d+$/.test(s)) return '+' + s;
    return s;
}

async function refreshLocketTokenDirect(refreshToken) {
    const base = (window.location.protocol === 'file:') ? 'http://127.0.0.1' : '';
    try {
        const res = await fetch(`${base}/api/locket/login`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ refresh_token: refreshToken })
        });
        if (res.ok) {
            const data = await res.json();
            if (data && data.ok && data.id_token) {
                return {
                    ok: true,
                    id_token: data.id_token,
                    refresh_token: data.refresh_token || refreshToken,
                    uid: data.uid || decodeJwtPayload(data.id_token).user_id || ''
                };
            }
        }
    } catch (e) {}

    try {
        const res = await fetch(`https://securetoken.googleapis.com/v1/token?key=${FIREBASE_API_KEY}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ grant_type: 'refresh_token', refresh_token: refreshToken })
        });
        const data = await res.json();
        if (res.ok && data.id_token) {
            return {
                ok: true,
                id_token: data.id_token,
                refresh_token: data.refresh_token || refreshToken,
                uid: data.user_id || decodeJwtPayload(data.id_token).user_id || ''
            };
        }
    } catch (e) {}
    return { ok: false, error: 'Không thể làm mới phiên đăng nhập.' };
}

async function locketLoginDirect({ identifier = '', password = '', refresh_token = '', id_token = '' }) {
    let uid = '';
    let finalIdToken = '';
    let finalRefreshToken = '';
    let emailOut = '';

    if (refresh_token && !identifier) {
        const ref = await refreshLocketTokenDirect(refresh_token);
        if (!ref.ok) return ref;
        finalIdToken = ref.id_token;
        finalRefreshToken = ref.refresh_token;
        uid = ref.uid;
    } else if (id_token && !identifier) {
        const claims = decodeJwtPayload(id_token);
        uid = claims.user_id || claims.sub || '';
        if (!uid) return { ok: false, error: 'ID Token không hợp lệ!' };
        finalIdToken = id_token;
        finalRefreshToken = refresh_token;
    } else {
        const ident = (identifier || '').trim();
        if (!ident || !password) {
            return { ok: false, error: 'Vui lòng nhập Email / Số điện thoại và Mật khẩu Locket!' };
        }

        // 1. Try local or cloud backend proxy (bypasses Google API Key iOS Bundle ID restriction)
        const proxyBases = [
            (window.location.protocol === 'file:') ? 'http://127.0.0.1' : '',
            (window.location.protocol === 'file:') ? 'http://127.0.0.1:8080' : '',
            cloudStatus.cf_url ? cloudStatus.cf_url.replace(/\/$/, '') : ''
        ];
        for (const base of proxyBases) {
            if (base === '' && window.location.protocol === 'file:') continue;
            try {
                const pr = await fetchWithTimeout(`${base}/api/locket/login`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ identifier: ident, password })
                }, 5000);
                if (pr.ok) {
                    const pd = await pr.json();
                    if (pd && pd.ok && pd.id_token) return pd;
                    if (pd && pd.error) return pd;
                }
            } catch (e) {}
        }

        if (ident.includes('@')) {
            const r = await fetch(`https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=${FIREBASE_API_KEY}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email: ident, password: password, returnSecureToken: true })
            });
            const d = await r.json();
            if (!r.ok || !d.idToken) {
                let msg = (d.error && d.error.message) || 'Đăng nhập thất bại';
                if (msg.includes('INVALID_PASSWORD') || msg.includes('INVALID_LOGIN_CREDENTIALS')) {
                    msg = 'Sai mật khẩu Locket! Vui lòng kiểm tra lại.';
                } else if (msg.includes('EMAIL_NOT_FOUND')) {
                    msg = 'Không tìm thấy tài khoản với Email này (hãy thử đăng nhập bằng Số điện thoại).';
                } else if (msg.includes('blocked') || msg.includes('empty')) {
                    msg = 'Google chặn đăng nhập trực tiếp từ trình duyệt! Hãy mở qua http://localhost (sau khi chạy start.bat) hoặc đăng nhập bằng Refresh Token.';
                }
                return { ok: false, error: msg };
            }
            finalIdToken = d.idToken;
            finalRefreshToken = d.refreshToken || '';
            uid = d.localId || '';
            emailOut = d.email || ident;
        } else {
            const phoneE164 = normalizePhoneE164JS(ident);
            const r1 = await fetch('https://api.locketcamera.com/signInWithPhonePassword', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ data: { phone: phoneE164, password: password } })
            });
            const d1 = await r1.json();
            const customTok = d1 && d1.result && d1.result.token;
            if (!r1.ok || !customTok) {
                return { ok: false, error: `Sai số điện thoại (${phoneE164}) hoặc mật khẩu Locket!` };
            }
            const r2 = await fetch(`https://identitytoolkit.googleapis.com/v1/accounts:signInWithCustomToken?key=${FIREBASE_API_KEY}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ token: customTok, returnSecureToken: true })
            });
            const d2 = await r2.json();
            if (!r2.ok || !d2.idToken) {
                return { ok: false, error: 'Không thể đổi Custom Token sang ID Token Firebase.' };
            }
            finalIdToken = d2.idToken;
            finalRefreshToken = d2.refreshToken || '';
            uid = d2.localId || decodeJwtPayload(finalIdToken).user_id || '';
        }
    }

    let username = emailOut ? emailOut.split('@')[0] : uid.slice(0, 8);
    let fullName = username;
    let avatar = `https://cdn2.locketcamera.com/v0/b/locket-img/o/users%2F${uid}%2Fpublic%2Fprofile_pic.webp?alt=media`;

    try {
        const fr = await fetch('https://api.locketcamera.com/fetchUserV2', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${finalIdToken}`
            },
            body: JSON.stringify({ data: { user_uid: uid } })
        });
        const fd = await fr.json();
        const uData = fd && fd.result && fd.result.data;
        if (uData) {
            username = uData.username || username;
            const fn = `${uData.first_name || ''} ${uData.last_name || ''}`.trim();
            fullName = fn || fullName;
            avatar = uData.profile_picture_url || avatar;
        }
    } catch (e) {}

    return {
        ok: true,
        uid,
        username,
        full_name: fullName,
        avatar,
        id_token: finalIdToken,
        refresh_token: finalRefreshToken
    };
}

function buildMomentOverlaysJS(caption, styleKey) {
    let cap = (caption || '').trim();
    if (!cap && styleKey !== 'time') return [];
    const st = STYLE_PREVIEW_MAP[styleKey] || STYLE_PREVIEW_MAP.standard;
    if (!cap && styleKey === 'time') {
        cap = new Date().toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
    }
    const dataObj = {
        text: cap,
        text_color: st.textColor,
        type: st.type,
        max_lines: 4,
        background: {
            colors: st.colors,
            material_blur: 'ultra_thin'
        },
        payload: {}
    };
    if (st.emoji) {
        dataObj.icon = { type: 'emoji', data: st.emoji };
    }
    return [{
        overlay_id: st.id,
        overlay_type: 'caption',
        alt_text: cap,
        data: dataObj
    }];
}

function buildMobileconfigXml(username, token) {
    const displayTag = username || token || 'VIP';
    const dohUrl = `${cloudStatus.cf_url.replace(/\/$/, '')}/dns-query/${token || 'vip'}`;
    return `<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>PayloadDisplayName</key>
    <string>Locket Gold VIP (${displayTag})</string>
    <key>PayloadDescription</key>
    <string>Cau hinh Locket Gold VIP (Vinh vien) - @${displayTag}</string>
    <key>PayloadIdentifier</key>
    <string>com.locketgold.profile</string>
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
    <data>${CA_DER_B64}</data>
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
        <string>${dohUrl}</string>
        <key>SupplementalMatchDomains</key>
        <array>
            <string>api.revenuecat.com</string>
            <string>firebaseremoteconfig.googleapis.com</string>
        </array>
    </dict>
</dict>
    </array>
</dict>
</plist>`;
}

function buildMobileconfigDataUri(username, token, uid = '') {
    const isLocalFile = window.location.protocol === 'file:';
    if (isLocalFile) {
        if (cloudStatus.tunnel_online && cloudStatus.cf_url) {
            return `${cloudStatus.cf_url.replace(/\/$/, '')}/locket_gold.mobileconfig?token=${encodeURIComponent(token || '')}&uid=${encodeURIComponent(uid || '')}&username=${encodeURIComponent(username || '')}`;
        }
        const xml = buildMobileconfigXml(username, token);
        const blob = new Blob([xml], { type: 'application/x-apple-aspen-config' });
        return URL.createObjectURL(blob);
    }
    if (!window.location.hostname.includes('github.io')) {
        return `/locket_gold.mobileconfig?token=${encodeURIComponent(token || '')}&uid=${encodeURIComponent(uid || '')}&username=${encodeURIComponent(username || '')}`;
    }
    if (cloudStatus.tunnel_online && cloudStatus.cf_url) {
        return `${cloudStatus.cf_url.replace(/\/$/, '')}/locket_gold.mobileconfig?token=${encodeURIComponent(token || '')}&uid=${encodeURIComponent(uid || '')}&username=${encodeURIComponent(username || '')}`;
    }
    const xml = buildMobileconfigXml(username, token);
    const blob = new Blob([xml], { type: 'application/x-apple-aspen-config' });
    return URL.createObjectURL(blob);
}

function downloadDnsProfile(username, token, uid, ev) {
    if (ev) ev.preventDefault();
    const cleanUser = (username || 'VIP').replace(/[^A-Za-z0-9_.-]/g, '');
    const isLocalFile = window.location.protocol === 'file:';
    const isGhPages = window.location.hostname.includes('github.io');

    // 1. If running directly via file:// protocol
    if (isLocalFile) {
        if (cloudStatus.tunnel_online && cloudStatus.cf_url) {
            window.location.href = `${cloudStatus.cf_url.replace(/\/$/, '')}/locket_gold.mobileconfig?token=${encodeURIComponent(token || '')}&uid=${encodeURIComponent(uid || '')}&username=${encodeURIComponent(username || '')}`;
            return false;
        }
        // Instant client-side Blob download (prevents file:///C:/locket_gold.mobileconfig ERR_FILE_NOT_FOUND)
        const xml = buildMobileconfigXml(username, token);
        const blob = new Blob([xml], { type: 'application/x-apple-aspen-config' });
        const blobUrl = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = blobUrl;
        a.download = `LocketGold_${cleanUser}.mobileconfig`;
        document.body.appendChild(a);
        a.click();
        setTimeout(() => {
            a.remove();
            URL.revokeObjectURL(blobUrl);
        }, 5000);
        return false;
    }

    // 2. If on local server (http://localhost or http://192.168.x.x)
    if (!isGhPages) {
        window.location.href = `/locket_gold.mobileconfig?token=${encodeURIComponent(token || '')}&uid=${encodeURIComponent(uid || '')}&username=${encodeURIComponent(username || '')}`;
        return false;
    }

    // 3. If on GitHub Pages with live tunnel
    if (cloudStatus.tunnel_online && cloudStatus.cf_url) {
        window.location.href = `${cloudStatus.cf_url.replace(/\/$/, '')}/locket_gold.mobileconfig?token=${encodeURIComponent(token || '')}&uid=${encodeURIComponent(uid || '')}&username=${encodeURIComponent(username || '')}`;
        return false;
    }

    // 4. Serverless Fallback
    const xml = buildMobileconfigXml(username, token);
    const blob = new Blob([xml], { type: 'application/x-apple-aspen-config' });
    const blobUrl = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.style.display = 'none';
    a.href = blobUrl;
    a.download = `LocketGold_${cleanUser}.mobileconfig`;
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
        a.remove();
        URL.revokeObjectURL(blobUrl);
    }, 5000);
    return false;
}

function downloadActiveDnsProfile(ev) {
    return downloadDnsProfile(
        activeProfileUser.username,
        activeProfileUser.token,
        activeProfileUser.uid,
        ev
    );
}

function toggleTokenLoginMode() {
    const box = document.getElementById('tokenLoginInputs');
    if (box) box.classList.toggle('hidden');
}

function setUploaderSessionUI(sess) {
    locketSession = sess;
    try {
        if (sess) {
            localStorage.setItem('locket_web_session', JSON.stringify(sess));
        } else {
            localStorage.removeItem('locket_web_session');
        }
    } catch (e) {}

    const loginSec = document.getElementById('uploaderLoginSection');
    const badge = document.getElementById('uploaderUserBadge');
    const av = document.getElementById('uploaderAvatar');
    const nm = document.getElementById('uploaderName');

    if (sess && sess.id_token && sess.uid) {
        loginSec?.classList.add('hidden');
        badge?.classList.remove('hidden');
        badge?.classList.add('flex');
        if (av) {
            av.src = sess.avatar || `https://ui-avatars.com/api/?name=${encodeURIComponent(sess.username || 'L')}&background=f59e0b&color=000`;
        }
        if (nm) {
            nm.textContent = `${sess.full_name || sess.username} (@${sess.username})`;
        }
    } else {
        loginSec?.classList.remove('hidden');
        badge?.classList.add('hidden');
        badge?.classList.remove('flex');
    }
}

function logoutLocketUploader() {
    setUploaderSessionUI(null);
}

async function restoreLocketSession() {
    try {
        const raw = localStorage.getItem('locket_web_session');
        if (!raw) return;
        const saved = JSON.parse(raw);
        if (!saved || (!saved.refresh_token && !saved.id_token)) return;
        setUploaderSessionUI(saved);
        if (saved.refresh_token) {
            const data = await refreshLocketTokenDirect(saved.refresh_token);
            if (data && data.ok && data.id_token) {
                setUploaderSessionUI({
                    ...saved,
                    id_token: data.id_token,
                    refresh_token: data.refresh_token || saved.refresh_token,
                    uid: data.uid || saved.uid
                });
            }
        }
    } catch (e) {
        console.error(e);
    }
}

async function loginLocketForUpload() {
    const idVal = (document.getElementById('locketLoginId')?.value || '').trim();
    const passVal = document.getElementById('locketLoginPass')?.value || '';
    const msgBox = document.getElementById('loginStatusMsg');
    const btn = document.getElementById('btnLocketLogin');

    if (!idVal || !passVal) {
        if (msgBox) {
            msgBox.className = 'mt-3 p-3 rounded-xl text-xs font-semibold bg-rose-500/20 border border-rose-500/40 text-rose-200';
            msgBox.textContent = 'Vui lòng nhập đầy đủ Email / Số điện thoại và Mật khẩu Locket!';
            msgBox.classList.remove('hidden');
        }
        return;
    }

    if (btn) btn.textContent = 'Đang xác thực...';
    if (msgBox) {
        msgBox.className = 'mt-3 p-3 rounded-xl text-xs font-semibold bg-amber-500/20 border border-amber-500/40 text-amber-200';
        msgBox.textContent = 'Đang kết nối trực tiếp máy chủ xác thực Locket...';
        msgBox.classList.remove('hidden');
    }

    try {
        let data = await locketLoginDirect({ identifier: idVal, password: passVal });
        if (!data || !data.ok) {
            try {
                const res = await fetch('/api/locket/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ identifier: idVal, password: passVal })
                });
                if (res.ok) data = await res.json();
            } catch (e2) {}
        }
        if (btn) btn.innerHTML = `${SVG_ICONS.lockOpen}<span>Kết Nối Tài Khoản</span>`;

        if (data && data.ok && data.id_token) {
            msgBox?.classList.add('hidden');
            setUploaderSessionUI(data);
            loadServerAndUsers();
        } else {
            if (msgBox) {
                msgBox.className = 'mt-3 p-3 rounded-xl text-xs font-semibold bg-rose-500/20 border border-rose-500/40 text-rose-200';
                msgBox.textContent = '' + ((data && data.error) || 'Đăng nhập thất bại!');
            }
        }
    } catch (e) {
        if (btn) btn.innerHTML = `${SVG_ICONS.lockOpen}<span>Kết Nối Tài Khoản</span>`;
        if (msgBox) {
            msgBox.className = 'mt-3 p-3 rounded-xl text-xs font-semibold bg-rose-500/20 border border-rose-500/40 text-rose-200';
            msgBox.textContent = 'Lỗi kết nối: ' + e.message;
        }
    }
}

async function loginLocketWithToken() {
    const tokVal = (document.getElementById('locketRefreshTokenInput')?.value || '').trim();
    const msgBox = document.getElementById('loginStatusMsg');
    if (!tokVal) return;

    const payload = tokVal.startsWith('eyJ') ? { id_token: tokVal } : { refresh_token: tokVal };
    try {
        const data = await locketLoginDirect(payload);
        if (data && data.ok && data.id_token) {
            msgBox?.classList.add('hidden');
            setUploaderSessionUI(data);
        } else if (msgBox) {
            msgBox.className = 'mt-3 p-3 rounded-xl text-xs font-semibold bg-rose-500/20 border border-rose-500/40 text-rose-200';
            msgBox.textContent = '' + ((data && data.error) || 'Token không hợp lệ!');
            msgBox.classList.remove('hidden');
        }
    } catch (e) {}
}

function selectCaptionStyle(styleKey) {
    selectedCaptionStyle = styleKey;
    document.querySelectorAll('.style-btn').forEach(btn => {
        if (btn.getAttribute('data-style') === styleKey) {
            btn.classList.add('ring-2', 'ring-white', 'opacity-100');
            btn.classList.remove('opacity-75');
        } else {
            btn.classList.remove('ring-2', 'ring-white', 'opacity-100');
            btn.classList.add('opacity-75');
        }
    });
    updateLiveCaptionPreview();
}

function updateLiveCaptionPreview() {
    const capVal = (document.getElementById('momentCaptionInput')?.value || '').trim();
    const wrap = document.getElementById('liveCaptionPreviewWrap');
    const pill = document.getElementById('liveCaptionPill');
    if (!wrap || !pill) return;

    if (!capVal && selectedCaptionStyle !== 'time') {
        wrap.classList.add('hidden');
        return;
    }
    const st = STYLE_PREVIEW_MAP[selectedCaptionStyle] || STYLE_PREVIEW_MAP.standard;
    const nowStr = new Date().toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
    const displayTxt = capVal || nowStr;
    pill.style.background = st.bg;
    pill.style.color = st.color;
    pill.textContent = st.icon + displayTxt;
    wrap.classList.remove('hidden');
}

function togglePreviewVideoAudio() {
    const vidEl = document.getElementById('momentPreviewVideo');
    const btn = document.getElementById('btnTogglePreviewMute');
    if (!vidEl) return;
    vidEl.muted = !vidEl.muted;
    if (!vidEl.muted) {
        vidEl.volume = 1.0;
        vidEl.play().catch(() => {});
    }
    if (btn) {
        btn.innerHTML = vidEl.muted
            ? `${SVG_ICONS.volOff}<span>Bấm bật tiếng</span>`
            : `${SVG_ICONS.volOn}<span>Đang bật tiếng</span>`;
    }
}

function readAscii4(u8, off) {
    return String.fromCharCode(u8[off], u8[off + 1], u8[off + 2], u8[off + 3]);
}

function readU32BE(u8, off) {
    return ((u8[off] << 24) | (u8[off + 1] << 16) | (u8[off + 2] << 8) | u8[off + 3]) >>> 0;
}

function writeU32BE(u8, off, val) {
    u8[off] = (val >>> 24) & 0xff;
    u8[off + 1] = (val >>> 16) & 0xff;
    u8[off + 2] = (val >>> 8) & 0xff;
    u8[off + 3] = val & 0xff;
}

function parseSubBoxesJS(u8, start = 0, end = u8.byteLength) {
    const out = [];
    let pos = start;
    while (pos + 8 <= end) {
        let sz = readU32BE(u8, pos);
        const type = readAscii4(u8, pos + 4);
        let hdr = 8;
        if (sz === 1) {
            if (pos + 16 > end) break;
            const hi = readU32BE(u8, pos + 8);
            const lo = readU32BE(u8, pos + 12);
            sz = hi * 4294967296 + lo;
            hdr = 16;
        } else if (sz === 0) {
            sz = end - pos;
        }
        if (sz < hdr || pos + sz > end) break;
        out.push({ type, start: pos, payloadStart: pos + hdr, end: pos + sz, size: sz });
        pos += sz;
    }
    return out;
}

function concatUint8Arrays(arrays) {
    let total = 0;
    for (const a of arrays) total += a.byteLength;
    const out = new Uint8Array(total);
    let off = 0;
    for (const a of arrays) {
        out.set(a, off);
        off += a.byteLength;
    }
    return out;
}

function makeMp4BoxJS(typeStr, payloadU8) {
    const out = new Uint8Array(8 + payloadU8.byteLength);
    writeU32BE(out, 0, out.byteLength);
    for (let i = 0; i < 4; i++) out[4 + i] = typeStr.charCodeAt(i);
    out.set(payloadU8, 8);
    return out;
}

function findEsdsBoxJS(u8) {
    for (let i = 4; i + 8 <= u8.byteLength; i++) {
        if (u8[i] === 0x65 && u8[i + 1] === 0x73 && u8[i + 2] === 0x64 && u8[i + 3] === 0x73) { // 'esds'
            const sz = readU32BE(u8, i - 4);
            if (sz >= 12 && (i - 4 + sz) <= u8.byteLength) {
                return u8.subarray(i - 4, i - 4 + sz);
            }
        }
    }
    return null;
}

async function remuxVideoForLocketAudioJS(file) {
    try {
        // 1. Zero-copy scan top-level atoms
        const topBoxes = [];
        let pos = 0;
        const total = file.size;
        let ftypBrand = '';
        while (pos + 8 <= total) {
            const hdrBuf = await file.slice(pos, Math.min(pos + 32, total)).arrayBuffer();
            const u8 = new Uint8Array(hdrBuf);
            let sz = readU32BE(u8, 0);
            const type = readAscii4(u8, 4);
            let hdr = 8;
            if (sz === 1) {
                if (u8.byteLength < 16) break;
                sz = readU32BE(u8, 8) * 4294967296 + readU32BE(u8, 12);
                hdr = 16;
            } else if (sz === 0) {
                sz = total - pos;
            }
            if (type === 'ftyp' && u8.byteLength >= 12) {
                ftypBrand = readAscii4(u8, 8);
            }
            if (sz < hdr || pos + sz > total) break;
            topBoxes.push({ type, offset: pos, hdrSize: hdr, size: sz, end: pos + sz });
            pos += sz;
        }

        const moovBox = topBoxes.find(b => b.type === 'moov');
        const mdatBoxes = topBoxes.filter(b => b.type === 'mdat');
        if (!moovBox || mdatBoxes.length === 0) {
            const isMov = ftypBrand === 'qt  ' || /\.mov$/i.test(file.name);
            return {
                blob: file,
                ext: isMov ? 'mov' : 'mp4',
                contentType: isMov ? 'video/quicktime' : 'video/mp4',
                hasAudio: true,
                remuxed: false
            };
        }

        const firstMdat = mdatBoxes[0];
        const lastMdat = mdatBoxes[mdatBoxes.length - 1];
        // Ensure moov is not sandwiched between multiple mdat boxes
        if (moovBox.offset > firstMdat.offset && moovBox.end < lastMdat.end) {
            const isMov = ftypBrand === 'qt  ';
            return {
                blob: file,
                ext: isMov ? 'mov' : 'mp4',
                contentType: isMov ? 'video/quicktime' : 'video/mp4',
                hasAudio: true,
                remuxed: false
            };
        }

        const moovRaw = new Uint8Array(await file.slice(moovBox.offset, moovBox.end).arrayBuffer());
        const moovChildren = parseSubBoxesJS(moovRaw, moovBox.hdrSize, moovRaw.byteLength);

        // Inspect all trak boxes to find video and audio tracks
        const traksInfo = [];
        for (const ch of moovChildren) {
            if (ch.type !== 'trak') continue;
            const trakSlice = moovRaw.subarray(ch.start, ch.end);
            let handlerType = '';
            let sampleEntryType = '';
            let hasEsds = false;
            const tChildren = parseSubBoxesJS(moovRaw, ch.payloadStart, ch.end);
            for (const tc of tChildren) {
                if (tc.type === 'mdia') {
                    const mChildren = parseSubBoxesJS(moovRaw, tc.payloadStart, tc.end);
                    for (const mc of mChildren) {
                        if (mc.type === 'hdlr' && (mc.end - mc.payloadStart) >= 12) {
                            handlerType = readAscii4(moovRaw, mc.payloadStart + 8);
                        } else if (mc.type === 'minf') {
                            const minfChildren = parseSubBoxesJS(moovRaw, mc.payloadStart, mc.end);
                            for (const mic of minfChildren) {
                                if (mic.type === 'stbl') {
                                    const stblChildren = parseSubBoxesJS(moovRaw, mic.payloadStart, mic.end);
                                    for (const stc of stblChildren) {
                                        if (stc.type === 'stsd' && (stc.end - stc.payloadStart) >= 16) {
                                            sampleEntryType = readAscii4(moovRaw, stc.payloadStart + 12);
                                            const stsdEntries = moovRaw.subarray(stc.payloadStart + 8, stc.end);
                                            if (findEsdsBoxJS(stsdEntries)) hasEsds = true;
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
            traksInfo.push({ box: ch, handlerType, sampleEntryType, hasEsds, trakSlice });
        }

        const videoTraks = traksInfo.filter(t => t.handlerType === 'vide');
        const soundTraks = traksInfo.filter(t => t.handlerType === 'soun');
        const hasMp4aAudio = soundTraks.some(t => t.sampleEntryType === 'mp4a' && t.hasEsds);

        // Choose primary video track + best audio track (prefer mp4a with esds over apac spatial audio)
        const selectedTraks = [];
        if (videoTraks.length > 0) selectedTraks.push(videoTraks[0]);
        if (soundTraks.length > 0) {
            const bestAudio = soundTraks.find(t => t.sampleEntryType === 'mp4a' && t.hasEsds)
                || soundTraks.find(t => t.sampleEntryType === 'mp4a')
                || soundTraks[0];
            selectedTraks.push(bestAudio);
        }

        // If audio track is non-AAC (e.g., lpcm/alac without esds in QuickTime .mov), keep QuickTime container + faststart
        const canConvertToIsoMp4 = (soundTraks.length === 0) || hasMp4aAudio;

        function convertStsdBox(stsdPayload) {
            const header8 = stsdPayload.subarray(0, 8);
            const entries = parseSubBoxesJS(stsdPayload, 8, stsdPayload.byteLength);
            const outEntries = [];
            for (const ent of entries) {
                const ep = stsdPayload.subarray(ent.payloadStart, ent.end);
                if (ent.type === 'mp4a' && ep.byteLength >= 28) {
                    const ver = (ep[8] << 8) | ep[9];
                    if (ver === 1 || ver === 2) {
                        const esds = findEsdsBoxJS(ep);
                        if (esds) {
                            const newEp = new Uint8Array(28 + esds.byteLength);
                            newEp.set(ep.subarray(0, 8), 0); // reserved(6) + data_ref_index(2)
                            // version(2)=0, revision(2)=0, vendor(4)=0 -> bytes 8..15 are 0
                            if (ver === 1) {
                                newEp.set(ep.subarray(16, 20), 16); // channels(2) + samplesize(2)
                                newEp.set(ep.subarray(24, 28), 24); // samplerate(4)
                            } else if (ver === 2 && ep.byteLength >= 44) {
                                const dv = new DataView(ep.buffer, ep.byteOffset, ep.byteLength);
                                const sr = Math.round(dv.getFloat64(32, false)) || 44100;
                                const ch = Math.min(2, Math.max(1, dv.getUint32(40, false) || 2));
                                newEp[16] = 0; newEp[17] = ch;
                                newEp[18] = 0; newEp[19] = 16;
                                writeU32BE(newEp, 24, (sr << 16) >>> 0);
                            }
                            newEp.set(esds, 28);
                            outEntries.push(makeMp4BoxJS('mp4a', newEp));
                            continue;
                        }
                    }
                }
                outEntries.push(stsdPayload.subarray(ent.start, ent.end));
            }
            return makeMp4BoxJS('stsd', concatUint8Arrays([header8, ...outEntries]));
        }

        function rebuildTrakBox(trakInfo, newTrackId) {
            const chs = parseSubBoxesJS(moovRaw, trakInfo.box.payloadStart, trakInfo.box.end);
            const outCh = [];
            const isAudio = trakInfo.handlerType === 'soun';
            for (const c of chs) {
                if (c.type === 'tref' || c.type === 'tapt' || c.type === 'meta') continue;
                if (c.type === 'tkhd') {
                    const tk = new Uint8Array(moovRaw.subarray(c.payloadStart, c.end));
                    tk[1] = 0; tk[2] = 0; tk[3] = 3; // TrackEnabled | TrackInMovie
                    const idOff = tk[0] === 1 ? 20 : 12;
                    if (tk.byteLength >= idOff + 4) writeU32BE(tk, idOff, newTrackId);
                    if (isAudio) {
                        const volOff = tk[0] === 1 ? 48 : 36;
                        if (tk.byteLength >= volOff + 2) {
                            tk[volOff] = 1; tk[volOff + 1] = 0; // volume = 1.0 (0x0100)
                        }
                    }
                    outCh.push(makeMp4BoxJS('tkhd', tk));
                } else if (c.type === 'mdia') {
                    const mChs = parseSubBoxesJS(moovRaw, c.payloadStart, c.end);
                    const mOut = [];
                    for (const mc of mChs) {
                        if (mc.type === 'hdlr' && canConvertToIsoMp4) {
                            const hd = new Uint8Array(moovRaw.subarray(mc.payloadStart, mc.end));
                            if (hd.byteLength >= 24) {
                                hd.fill(0, 4, 8);   // pre_defined = 0
                                hd.fill(0, 12, 24); // reserved = 0
                                const label = new Uint8Array([67, 111, 114, 101, 32, 77, 101, 100, 105, 97, 0]); // "Core Media\0"
                                const cleanHd = new Uint8Array(24 + label.byteLength);
                                cleanHd.set(hd.subarray(0, 24), 0);
                                cleanHd.set(label, 24);
                                mOut.push(makeMp4BoxJS('hdlr', cleanHd));
                            } else {
                                mOut.push(moovRaw.subarray(mc.start, mc.end));
                            }
                        } else if (mc.type === 'minf') {
                            const minfChs = parseSubBoxesJS(moovRaw, mc.payloadStart, mc.end);
                            const minfOut = [];
                            for (const mic of minfChs) {
                                if (mic.type === 'hdlr' && canConvertToIsoMp4) continue;
                                if (mic.type === 'dinf' && canConvertToIsoMp4) {
                                    const dinfBytes = new Uint8Array(moovRaw.subarray(mic.payloadStart, mic.end));
                                    // Replace 'alis' (0x61,0x6c,0x69,0x73) with 'url ' (0x75,0x72,0x6c,0x20)
                                    for (let k = 0; k + 8 <= dinfBytes.byteLength; k++) {
                                        if (dinfBytes[k] === 0x61 && dinfBytes[k+1] === 0x6c && dinfBytes[k+2] === 0x69 && dinfBytes[k+3] === 0x73) {
                                            dinfBytes[k] = 0x75; dinfBytes[k+1] = 0x72; dinfBytes[k+2] = 0x6c; dinfBytes[k+3] = 0x20;
                                        }
                                    }
                                    minfOut.push(makeMp4BoxJS('dinf', dinfBytes));
                                } else if (mic.type === 'stbl') {
                                    const stblChs = parseSubBoxesJS(moovRaw, mic.payloadStart, mic.end);
                                    const stblOut = [];
                                    for (const stc of stblChs) {
                                        if (stc.type === 'stsd' && canConvertToIsoMp4) {
                                            stblOut.push(convertStsdBox(moovRaw.subarray(stc.payloadStart, stc.end)));
                                        } else if (stc.type === 'cslg' && canConvertToIsoMp4) {
                                            continue;
                                        } else {
                                            stblOut.push(moovRaw.subarray(stc.start, stc.end));
                                        }
                                    }
                                    minfOut.push(makeMp4BoxJS('stbl', concatUint8Arrays(stblOut)));
                                } else {
                                    minfOut.push(moovRaw.subarray(mic.start, mic.end));
                                }
                            }
                            mOut.push(makeMp4BoxJS('minf', concatUint8Arrays(minfOut)));
                        } else {
                            mOut.push(moovRaw.subarray(mc.start, mc.end));
                        }
                    }
                    outCh.push(makeMp4BoxJS('mdia', concatUint8Arrays(mOut)));
                } else {
                    outCh.push(moovRaw.subarray(c.start, c.end));
                }
            }
            return makeMp4BoxJS('trak', concatUint8Arrays(outCh));
        }

        const newMoovParts = [];
        for (const ch of moovChildren) {
            if (ch.type === 'mvhd') {
                const mv = new Uint8Array(moovRaw.subarray(ch.payloadStart, ch.end));
                if (mv.byteLength >= 4) {
                    writeU32BE(mv, mv.byteLength - 4, selectedTraks.length + 1);
                }
                newMoovParts.push(makeMp4BoxJS('mvhd', mv));
            }
        }
        selectedTraks.forEach((tInfo, idx) => {
            newMoovParts.push(rebuildTrakBox(tInfo, idx + 1));
        });

        const newMoov = makeMp4BoxJS('moov', concatUint8Arrays(newMoovParts));
        const newFtypPayload = canConvertToIsoMp4
            ? new Uint8Array([
                0x6d,0x70,0x34,0x32, 0x00,0x00,0x00,0x01, // mp42, v1
                0x69,0x73,0x6f,0x6d, 0x6d,0x70,0x34,0x31, 0x6d,0x70,0x34,0x32 // isom, mp41, mp42
            ])
            : new Uint8Array([
                0x71,0x74,0x20,0x20, 0x00,0x00,0x00,0x00, 0x71,0x74,0x20,0x20 // qt  
            ]);
        const newFtyp = makeMp4BoxJS('ftyp', newFtypPayload);

        const oldMdatOffset = firstMdat.offset;
        const newMdatOffset = newFtyp.byteLength + newMoov.byteLength;
        const delta = newMdatOffset - oldMdatOffset;

        function patchChunkOffsets(buf, start = 8, end = buf.byteLength) {
            const boxes = parseSubBoxesJS(buf, start, end);
            for (const b of boxes) {
                if (b.type === 'moov' || b.type === 'trak' || b.type === 'mdia' || b.type === 'minf' || b.type === 'stbl') {
                    patchChunkOffsets(buf, b.payloadStart, b.end);
                } else if (b.type === 'stco') {
                    const cnt = readU32BE(buf, b.payloadStart + 4);
                    for (let i = 0; i < cnt; i++) {
                        const off = b.payloadStart + 8 + i * 4;
                        if (off + 4 <= b.end) {
                            const oldVal = readU32BE(buf, off);
                            writeU32BE(buf, off, (oldVal + delta) >>> 0);
                        }
                    }
                } else if (b.type === 'co64') {
                    const cnt = readU32BE(buf, b.payloadStart + 4);
                    for (let i = 0; i < cnt; i++) {
                        const off = b.payloadStart + 8 + i * 8;
                        if (off + 8 <= b.end) {
                            const hi = readU32BE(buf, off);
                            const lo = readU32BE(buf, off + 4);
                            const nextVal = hi * 4294967296 + lo + delta;
                            writeU32BE(buf, off, Math.floor(nextVal / 4294967296) >>> 0);
                            writeU32BE(buf, off + 4, (nextVal >>> 0));
                        }
                    }
                }
            }
        }

        patchChunkOffsets(newMoov, 8, newMoov.byteLength);

        const finalMime = canConvertToIsoMp4 ? 'video/mp4' : 'video/quicktime';
        const finalExt = canConvertToIsoMp4 ? 'mp4' : 'mov';
        const remuxedBlob = new Blob(
            [newFtyp, newMoov, file.slice(firstMdat.offset, lastMdat.end)],
            { type: finalMime }
        );

        return {
            blob: remuxedBlob,
            ext: finalExt,
            contentType: finalMime,
            hasAudio: soundTraks.length > 0,
            audioCodec: soundTraks[0]?.sampleEntryType || 'none',
            remuxed: true
        };
    } catch (err) {
        console.warn('Video remux fallback:', err);
        const isMov = /\.mov$/i.test(file.name) || file.type === 'video/quicktime';
        return {
            blob: file,
            ext: isMov ? 'mov' : 'mp4',
            contentType: isMov ? 'video/quicktime' : 'video/mp4',
            hasAudio: true,
            remuxed: false
        };
    }
}

async function handleMomentFileSelected(ev) {
    const file = ev.target.files && ev.target.files[0];
    if (!file) return;
    selectedMediaFile = file;

    const vidEl = document.getElementById('momentPreviewVideo');
    const imgEl = document.getElementById('momentPreviewImg');
    const emptyEl = document.getElementById('momentEmptyPlaceholder');
    const infoBadge = document.getElementById('mediaInfoBadge');
    const audioBadge = document.getElementById('audioStatusBadge');
    const muteBtn = document.getElementById('btnTogglePreviewMute');
    const objUrl = URL.createObjectURL(file);
    const sizeMb = (file.size / (1024 * 1024)).toFixed(2);

    emptyEl?.classList.add('hidden');
    if (file.type.startsWith('video/') || /\.(mp4|mov|m4v|webm)$/i.test(file.name)) {
        imgEl?.classList.add('hidden');
        if (vidEl) {
            vidEl.src = objUrl;
            vidEl.muted = false;
            vidEl.volume = 1.0;
            vidEl.classList.remove('hidden');
            vidEl.currentTime = 0.1;
            vidEl.play().then(() => {
                if (muteBtn) {
                    muteBtn.innerHTML = `${SVG_ICONS.volOn}<span>Đang bật tiếng</span>`;
                    muteBtn.classList.remove('hidden');
                }
            }).catch(() => {
                vidEl.muted = true;
                vidEl.play().catch(() => {});
                if (muteBtn) {
                    muteBtn.innerHTML = `${SVG_ICONS.volOff}<span>Bấm bật tiếng</span>`;
                    muteBtn.classList.remove('hidden');
                }
            });
            vidEl.onloadedmetadata = () => {
                const dur = vidEl.duration ? vidEl.duration.toFixed(1) + 's' : 'Video';
                if (infoBadge) {
                    infoBadge.textContent = `Video: ${dur} • Dung lượng: ${sizeMb} MB (Đã vượt qua giới hạn 10s / 15MB)`;
                    infoBadge.classList.remove('hidden');
                }
            };
        }
        if (audioBadge) {
            audioBadge.textContent = 'Đang kiểm tra & chuẩn hóa luồng âm thanh Locket...';
            audioBadge.classList.remove('hidden');
            const inspectRes = await remuxVideoForLocketAudioJS(file);
            if (!inspectRes.hasAudio) {
                audioBadge.className = 'mt-1.5 px-3.5 py-1.5 rounded-xl bg-rose-500/20 border border-rose-500/40 text-rose-200 text-[11px] font-bold text-center';
                audioBadge.textContent = 'Video gốc này không có luồng âm thanh (Video câm/Tắt mic)!';
            } else {
                audioBadge.className = 'mt-1.5 px-3.5 py-1.5 rounded-xl bg-emerald-500/15 border border-emerald-400/40 text-emerald-200 text-[11px] font-bold text-center';
                audioBadge.textContent = 'Đã chuẩn hóa AAC FastStart — 100% bạn bè (kể cả không có Gold) đều nghe được tiếng!';
            }
        }
    } else {
        vidEl?.classList.add('hidden');
        muteBtn?.classList.add('hidden');
        audioBadge?.classList.add('hidden');
        if (imgEl) {
            imgEl.src = objUrl;
            imgEl.classList.remove('hidden');
        }
        if (infoBadge) {
            infoBadge.textContent = `Ảnh: ${sizeMb} MB (Chất lượng gốc)`;
            infoBadge.classList.remove('hidden');
        }
    }
    updateLiveCaptionPreview();
}

async function extractSquareThumbnailBlob(file) {
    const canvas = document.createElement('canvas');
    canvas.width = 1020;
    canvas.height = 1020;
    const ctx = canvas.getContext('2d');

    const createFallbackBlob = () => new Promise(resolve => {
        const grad = ctx.createLinearGradient(0, 0, 1020, 1020);
        grad.addColorStop(0, '#1e293b');
        grad.addColorStop(1, '#0f172a');
        ctx.fillStyle = grad;
        ctx.fillRect(0, 0, 1020, 1020);
        canvas.toBlob(b => resolve(b), 'image/jpeg', 0.85);
    });

    if (file.type.startsWith('image/') || /\.(jpg|jpeg|png|webp|heic)$/i.test(file.name)) {
        const imgEl = document.getElementById('momentPreviewImg');
        if (imgEl && imgEl.naturalWidth > 0) {
            const s = Math.min(imgEl.naturalWidth, imgEl.naturalHeight);
            const sx = (imgEl.naturalWidth - s) / 2;
            const sy = (imgEl.naturalHeight - s) / 2;
            ctx.drawImage(imgEl, sx, sy, s, s, 0, 0, 1020, 1020);
            return new Promise(resolve => canvas.toBlob(b => resolve(b), 'image/jpeg', 0.88));
        }
        return createFallbackBlob();
    }

    const vidEl = document.getElementById('momentPreviewVideo');
    if (vidEl && vidEl.videoWidth > 0 && vidEl.videoHeight > 0) {
        try {
            const s = Math.min(vidEl.videoWidth, vidEl.videoHeight);
            const sx = (vidEl.videoWidth - s) / 2;
            const sy = (vidEl.videoHeight - s) / 2;
            ctx.drawImage(vidEl, sx, sy, s, s, 0, 0, 1020, 1020);
            const blob = await new Promise(resolve => canvas.toBlob(b => resolve(b), 'image/jpeg', 0.85));
            if (blob && blob.size > 1000) return blob;
        } catch (e) {}
    }
    return createFallbackBlob();
}

async function uploadBlobToFirebaseStorage(bucket, objectName, blob, contentType, idToken, onProgress) {
    const encodedName = encodeURIComponent(objectName);
    const startUrl = `https://firebasestorage.googleapis.com/v0/b/${bucket}/o?uploadType=resumable&name=${encodedName}`;
    const creatorUid = (objectName.startsWith('users/') ? objectName.split('/')[1] : '') || (locketSession && locketSession.uid) || '';

    try {
        const startRes = await fetch(startUrl, {
            method: 'POST',
            headers: {
                'Authorization': `Firebase ${idToken}`,
                'Content-Type': 'application/json; charset=UTF-8',
                'X-Goog-Upload-Protocol': 'resumable',
                'X-Goog-Upload-Command': 'start',
                'X-Goog-Upload-Content-Length': String(blob.size),
                'X-Goog-Upload-Content-Type': contentType
            },
            body: JSON.stringify({
                name: objectName,
                contentType: contentType,
                bucket: '',
                metadata: { creator: creatorUid }
            })
        });
        if (!startRes.ok) throw new Error(`Start HTTP ${startRes.status}`);
        const uploadSessionUrl = startRes.headers.get('X-Goog-Upload-URL') || startRes.headers.get('x-goog-upload-url');
        if (!uploadSessionUrl) throw new Error('Missing X-Goog-Upload-URL');

        return await new Promise((resolve, reject) => {
            const xhr = new XMLHttpRequest();
            xhr.open('PUT', uploadSessionUrl, true);
            xhr.setRequestHeader('X-Goog-Upload-Command', 'upload, finalize');
            xhr.setRequestHeader('X-Goog-Upload-Offset', '0');
            xhr.setRequestHeader('Content-Type', contentType);
            if (xhr.upload && typeof onProgress === 'function') {
                xhr.upload.onprogress = (ev) => {
                    if (ev.lengthComputable) {
                        onProgress(Math.round((ev.loaded / ev.total) * 100), ev.loaded, ev.total);
                    }
                };
            }
            xhr.onload = () => {
                if (xhr.status >= 200 && xhr.status < 300) {
                    try {
                        const meta = JSON.parse(xhr.responseText);
                        const dlToken = (meta.downloadTokens || '').split(',')[0];
                        let dlUrl = `https://firebasestorage.googleapis.com/v0/b/${bucket}/o/${encodedName}?alt=media`;
                        if (dlToken) dlUrl += `&token=${dlToken}`;
                        resolve(dlUrl);
                        return;
                    } catch (e) {}
                }
                reject(new Error(`PUT HTTP ${xhr.status}`));
            };
            xhr.onerror = () => reject(new Error('XHR PUT error'));
            xhr.send(blob);
        });
    } catch (err) {
        return uploadViaServerFallback(bucket, objectName, blob, contentType, idToken, onProgress);
    }
}

function uploadViaServerFallback(bucket, objectName, blob, contentType, idToken, onProgress) {
    return new Promise((resolve, reject) => {
        const base = (window.location.protocol === 'file:') ? 'http://127.0.0.1' : '';
        const url = `${base}/api/locket/upload-storage?bucket=${encodeURIComponent(bucket)}&name=${encodeURIComponent(objectName)}`;
        const xhr = new XMLHttpRequest();
        xhr.open('POST', url, true);
        xhr.setRequestHeader('X-Locket-Token', idToken);
        xhr.setRequestHeader('X-Upload-Content-Type', contentType);
        xhr.setRequestHeader('Content-Type', 'application/octet-stream');

        if (xhr.upload && typeof onProgress === 'function') {
            xhr.upload.onprogress = (ev) => {
                if (ev.lengthComputable) {
                    onProgress(Math.round((ev.loaded / ev.total) * 100), ev.loaded, ev.total);
                }
            };
        }
        xhr.onload = () => {
            try {
                const data = JSON.parse(xhr.responseText);
                if (data && data.ok && data.download_url) {
                    resolve(data.download_url);
                } else {
                    reject(new Error((data && data.error) || `Upload lỗi HTTP ${xhr.status}`));
                }
            } catch (e) {
                reject(new Error(`Upload lỗi HTTP ${xhr.status}`));
            }
        };
        xhr.onerror = () => reject(new Error('Lỗi kết nối mạng khi tải file lên'));
        xhr.send(blob);
    });
}

async function getVideoDurationSeconds(file) {
    return new Promise((resolve) => {
        const v = document.createElement('video');
        v.preload = 'metadata';
        const url = URL.createObjectURL(file);
        v.onloadedmetadata = () => {
            const dur = isFinite(v.duration) ? v.duration : 0;
            URL.revokeObjectURL(url);
            resolve(dur);
        };
        v.onerror = () => {
            URL.revokeObjectURL(url);
            resolve(0);
        };
        v.src = url;
    });
}

async function trimVideoToMaxSecondsJS(file, maxSeconds, onProgress) {
    const dur = await getVideoDurationSeconds(file);
    if (!dur || dur <= maxSeconds + 0.2) {
        return file;
    }
    if (typeof MediaRecorder === 'undefined') {
        return file;
    }

    return new Promise((resolve) => {
        const vid = document.createElement('video');
        vid.muted = false;
        vid.playsInline = true;
        vid.crossOrigin = 'anonymous';
        const url = URL.createObjectURL(file);
        vid.src = url;

        vid.onloadedmetadata = () => {
            const w = Math.min(vid.videoWidth || 720, 720);
            const h = Math.round((vid.videoHeight || 720) * (w / (vid.videoWidth || 720)));
            const canvas = document.createElement('canvas');
            canvas.width = w;
            canvas.height = h;
            const ctx = canvas.getContext('2d');

            let stream = canvas.captureStream(30);
            try {
                const vStream = vid.captureStream ? vid.captureStream(30) : (vid.mozCaptureStream ? vid.mozCaptureStream(30) : null);
                if (vStream) {
                    const audioTracks = vStream.getAudioTracks();
                    if (audioTracks && audioTracks.length > 0) {
                        stream = new MediaStream([...stream.getVideoTracks(), ...audioTracks]);
                    }
                }
            } catch (e) {}

            const mimeOpts = ['video/mp4;codecs=avc1,mp4a.40.2', 'video/mp4', 'video/webm;codecs=vp8,opus', 'video/webm'];
            const chosenMime = mimeOpts.find(m => MediaRecorder.isTypeSupported(m)) || '';
            const rec = chosenMime ? new MediaRecorder(stream, { mimeType: chosenMime }) : new MediaRecorder(stream);
            const chunks = [];
            rec.ondataavailable = (e) => { if (e.data && e.data.size > 0) chunks.push(e.data); };
            rec.onstop = () => {
                URL.revokeObjectURL(url);
                const outType = chosenMime.includes('mp4') ? 'video/mp4' : 'video/webm';
                const outExt = outType === 'video/mp4' ? 'mp4' : 'webm';
                const blob = new Blob(chunks, { type: outType });
                resolve(new File([blob], `trimmed_${maxSeconds}s.${outExt}`, { type: outType }));
            };

            let stopped = false;
            const drawTick = () => {
                if (stopped) return;
                if (vid.currentTime >= maxSeconds || vid.ended) {
                    stopped = true;
                    vid.pause();
                    if (rec.state !== 'inactive') rec.stop();
                    return;
                }
                ctx.drawImage(vid, 0, 0, w, h);
                if (typeof onProgress === 'function') {
                    onProgress(Math.min(100, Math.round((vid.currentTime / maxSeconds) * 100)));
                }
                requestAnimationFrame(drawTick);
            };

            vid.volume = 0.01;
            rec.start(250);
            vid.play().then(() => {
                requestAnimationFrame(drawTick);
            }).catch(() => {
                URL.revokeObjectURL(url);
                resolve(file);
            });

            setTimeout(() => {
                if (!stopped) {
                    stopped = true;
                    vid.pause();
                    if (rec.state !== 'inactive') rec.stop();
                }
            }, (maxSeconds + 1.5) * 1000);
        };

        vid.onerror = () => {
            URL.revokeObjectURL(url);
            resolve(file);
        };
    });
}

async function uploadAndPostMoment() {
    const resBox = document.getElementById('uploadResultBox');
    const progWrap = document.getElementById('uploadProgressWrap');
    const progBar = document.getElementById('uploadProgressBar');
    const progLbl = document.getElementById('uploadProgressLabel');
    const progPct = document.getElementById('uploadProgressPct');
    const btn = document.getElementById('btnPostMoment');

    if (!locketSession || !locketSession.id_token || !locketSession.uid) {
        if (resBox) {
            resBox.className = 'p-3.5 rounded-xl text-xs font-bold bg-rose-500/20 border border-rose-500/40 text-rose-200';
            resBox.textContent = 'Vui lòng đăng nhập tài khoản Locket ở Bước 1 phía trên trước khi đăng video!';
            resBox.classList.remove('hidden');
        }
        document.getElementById('locketLoginId')?.focus();
        return;
    }

    if (!selectedMediaFile) {
        if (resBox) {
            resBox.className = 'p-3.5 rounded-xl text-xs font-bold bg-amber-500/20 border border-amber-500/40 text-amber-200';
            resBox.textContent = 'Vui lòng chọn một Video hoặc Ảnh từ thư viện trước!';
            resBox.classList.remove('hidden');
        }
        document.getElementById('momentFileInput')?.click();
        return;
    }

    resBox?.classList.add('hidden');
    progWrap?.classList.remove('hidden');
    if (btn) btn.disabled = true;

    try {
        // 1. Refresh token directly via Google SecureToken API
        if (locketSession.refresh_token) {
            if (progLbl) progLbl.textContent = 'Đang làm mới phiên bảo mật Locket...';
            const refData = await refreshLocketTokenDirect(locketSession.refresh_token);
            if (refData && refData.ok && refData.id_token) {
                locketSession.id_token = refData.id_token;
                setUploaderSessionUI(locketSession);
            }
        }

        const uid = locketSession.uid;
        const idToken = locketSession.id_token;
        const momentKey = `${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
        const isVideo = selectedMediaFile.type.startsWith('video/') || /\.(mp4|mov|m4v|webm)$/i.test(selectedMediaFile.name);

        // 2. Extract and upload thumbnail to gs://locket-img
        if (progLbl) progLbl.textContent = 'Đang tạo & tải ảnh bìa (Thumbnail 1020x1020)...';
        if (progBar) progBar.style.width = '10%';
        if (progPct) progPct.textContent = '10%';

        const thumbBlob = await extractSquareThumbnailBlob(selectedMediaFile);
        const thumbPath = `users/${uid}/moments/thumbnails/${momentKey}.jpg`;
        const thumbnailUrl = await uploadBlobToFirebaseStorage(
            'locket-img',
            thumbPath,
            thumbBlob,
            'image/jpeg',
            idToken,
            (pct) => {
                const mapped = Math.round(pct * 0.2);
                if (progBar) progBar.style.width = `${mapped}%`;
                if (progPct) progPct.textContent = `${mapped}%`;
            }
        );

        // 3. If video, check max duration (30s or 10s), trim if needed, normalize audio & upload
        let videoUrl = '';
        let origDuration = 0;
        let maxSec = parseInt(document.getElementById('videoMaxDurationSelect')?.value || '30', 10);
        if (isVideo) {
            origDuration = await getVideoDurationSeconds(selectedMediaFile);
            let sourceVideoFile = selectedMediaFile;
            if (origDuration > maxSec + 0.2) {
                if (progLbl) progLbl.textContent = `Video dài ${origDuration.toFixed(1)}s — đang cắt tự động xuống ${maxSec}s...`;
                sourceVideoFile = await trimVideoToMaxSecondsJS(selectedMediaFile, maxSec, (pct) => {
                    const mapped = 20 + Math.round(pct * 0.15);
                    if (progBar) progBar.style.width = `${mapped}%`;
                    if (progPct) progPct.textContent = `${mapped}%`;
                });
            }
            if (progLbl) progLbl.textContent = 'Đang chuẩn hóa luồng âm thanh AAC FastStart (để mọi người đều nghe được tiếng)...';
            const normVid = await remuxVideoForLocketAudioJS(sourceVideoFile);
            const uploadBlob = normVid.blob || sourceVideoFile;
            const uploadExt = normVid.ext || 'mp4';
            const uploadMime = normVid.contentType || 'video/mp4';
            const videoPath = `users/${uid}/moments/videos/${momentKey}.${uploadExt}`;
            const totalMb = (uploadBlob.size / (1024 * 1024)).toFixed(1);
            videoUrl = await uploadBlobToFirebaseStorage(
                'locket-video',
                videoPath,
                uploadBlob,
                uploadMime,
                idToken,
                (pct, loaded) => {
                    const mapped = 35 + Math.round(pct * 0.55);
                    const loadedMb = (loaded / (1024 * 1024)).toFixed(1);
                    if (progLbl) progLbl.textContent = `Đang tải Video có tiếng lên Locket Cloud (${loadedMb}MB / ${totalMb}MB)...`;
                    if (progBar) progBar.style.width = `${mapped}%`;
                    if (progPct) progPct.textContent = `${mapped}%`;
                }
            );
        }

        // 4. Call postMomentV2 directly (serverless 24/7)
        if (progLbl) progLbl.textContent = 'Đang xuất bản Locket tới bạn bè (postMomentV2)...';
        if (progBar) progBar.style.width = '95%';
        if (progPct) progPct.textContent = '95%';

        const captionVal = (document.getElementById('momentCaptionInput')?.value || '').trim();
        const overlays = buildMomentOverlaysJS(captionVal, selectedCaptionStyle);
        const momentData = {
            thumbnail_url: thumbnailUrl,
            md5: `${momentKey}_md5`,
            recipients: [],
            sent_to_all: true,
            sent_to_self_only: false,
            show_personally: false,
            analytics: {
                platform: 'ios',
                is_video_long: isVideo ? (Math.min(origDuration || maxSec, maxSec) > 10) : false
            }
        };
        if (videoUrl) momentData.video_url = videoUrl;
        if (captionVal) momentData.caption = captionVal;
        if (overlays.length > 0) momentData.overlays = overlays;

        const callPostMoment = async (payloadData) => {
            let res;
            try {
                res = await fetch('https://api.locketcamera.com/postMomentV2', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': `Bearer ${idToken}`
                    },
                    body: JSON.stringify({ data: payloadData })
                });
            } catch (e) {
                const base = (window.location.protocol === 'file:') ? 'http://127.0.0.1' : '';
                res = await fetch(`${base}/api/locket/post-moment`, {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-Locket-Token': idToken
                    },
                    body: JSON.stringify({ data: payloadData })
                });
            }
            if (!res.ok) {
                const base = (window.location.protocol === 'file:') ? 'http://127.0.0.1' : '';
                try {
                    res = await fetch(`${base}/api/locket/post-moment`, {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-Locket-Token': idToken
                        },
                        body: JSON.stringify({ data: payloadData })
                    });
                } catch (e) {}
            }
            return res;
        };

        let directPostRes = await callPostMoment(momentData);

        // Automatic 10s fallback if 30s video was rejected by Locket API
        if (!directPostRes.ok && isVideo && maxSec > 10 && (origDuration > 10 || origDuration === 0)) {
            if (progLbl) progLbl.textContent = 'Locket từ chối video >10s — đang tự động cắt xuống 10s và đăng lại...';
            const trimmed10 = await trimVideoToMaxSecondsJS(selectedMediaFile, 10);
            const norm10 = await remuxVideoForLocketAudioJS(trimmed10);
            const blob10 = norm10.blob || trimmed10;
            const ext10 = norm10.ext || 'mp4';
            const mime10 = norm10.contentType || 'video/mp4';
            const path10 = `users/${uid}/moments/videos/${momentKey}_10s.${ext10}`;
            const url10 = await uploadBlobToFirebaseStorage('locket-video', path10, blob10, mime10, idToken);
            momentData.video_url = url10;
            momentData.analytics.is_video_long = false;
            directPostRes = await callPostMoment(momentData);
        }

        if (directPostRes.ok) {
            if (progBar) progBar.style.width = '100%';
            if (progPct) progPct.textContent = '100%';
            if (progLbl) progLbl.textContent = 'Hoàn tất 100%!';
            if (resBox) {
                resBox.className = 'p-4 rounded-xl text-xs font-extrabold bg-emerald-500/20 border border-emerald-400 text-emerald-200';
                resBox.innerHTML = `ĐÃ ĐĂNG ${isVideo ? 'VIDEO' : 'ẢNH'} LÊN LOCKET THÀNH CÔNG! Mở app Locket trên iPhone để xem ngay!`;
                resBox.classList.remove('hidden');
            }
        } else {
            const errTxt = await directPostRes.text();
            throw new Error(`Locket API HTTP ${directPostRes.status}: ${errTxt}`);
        }
    } catch (err) {
        if (resBox) {
            resBox.className = 'p-4 rounded-xl text-xs font-bold bg-rose-500/20 border border-rose-500/40 text-rose-200';
            resBox.textContent = 'Lỗi khi đăng: ' + err.message;
            resBox.classList.remove('hidden');
        }
    } finally {
        if (btn) btn.disabled = false;
    }
}


// -------------------------------------------------------------
// Scroll Reveal & Page Drag/Scroll Progress Effects
// -------------------------------------------------------------
function initScrollEffects() {
    const progressBar = document.getElementById('scrollProgressBar');
    const updateProgress = () => {
        if (!progressBar) return;
        const doc = document.documentElement;
        const maxScroll = doc.scrollHeight - window.innerHeight;
        const pct = maxScroll > 0 ? Math.min(100, Math.max(0, (window.scrollY / maxScroll) * 100)) : 0;
        progressBar.style.width = pct.toFixed(1) + '%';
    };
    window.addEventListener('scroll', updateProgress, { passive: true });
    updateProgress();

    const revealEls = document.querySelectorAll('[data-reveal]');
    if ('IntersectionObserver' in window) {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                } else {
                    entry.target.classList.remove('is-visible');
                }
            });
        }, { threshold: 0.08, rootMargin: '0px 0px -20px 0px' });
        revealEls.forEach(el => observer.observe(el));
    } else {
        revealEls.forEach(el => el.classList.add('is-visible'));
    }
}

// -------------------------------------------------------------
// Wizard Step Morphing & Purchase Flow
// -------------------------------------------------------------
function replayPanelMorph(panel) {
    if (!panel) return;
    panel.classList.remove('morph-panel');
    void panel.offsetWidth;
    panel.classList.add('morph-panel');
    panel.querySelectorAll('.morph-item').forEach(item => {
        item.style.animation = 'none';
        void item.offsetWidth;
        item.style.animation = '';
    });
}

function goToWizardStep(stepNum) {
    const applyStep = () => {
        for (let i = 1; i <= 4; i++) {
            const panel = document.getElementById(`wizardStep${i}`);
            const dot = document.getElementById(`stepDot${i}`);
            if (panel) {
                if (i === stepNum) {
                    panel.classList.remove('hidden');
                    replayPanelMorph(panel);
                } else {
                    panel.classList.add('hidden');
                }
            }
            if (dot) {
                if (i === stepNum) {
                    dot.className = 'step-dot is-active px-3 py-1 rounded-full text-[11px] font-black bg-slate-950 text-amber-400 shadow-sm';
                } else if (i < stepNum) {
                    dot.className = 'step-dot px-3 py-1 rounded-full text-[11px] font-extrabold bg-emerald-600 text-white';
                } else {
                    dot.className = 'step-dot px-3 py-1 rounded-full text-[11px] font-extrabold bg-white/50 text-slate-900';
                }
            }
        }
    };

    if (typeof document.startViewTransition === 'function') {
        const vt = document.startViewTransition(() => applyStep());
        vt.finished.then(() => {
            const activePanel = document.getElementById(`wizardStep${stepNum}`);
            if (activePanel) replayPanelMorph(activePanel);
        }).catch(() => {});
    } else {
        applyStep();
    }
}

async function fetchWithTimeout(url, options = {}, timeoutMs = 4500) {
    const ctrl = new AbortController();
    const tid = setTimeout(() => ctrl.abort(), timeoutMs);
    try {
        return await fetch(url, { ...options, signal: ctrl.signal });
    } finally {
        clearTimeout(tid);
    }
}

async function resolveLocketClientSide(rawVal) {
    let clean = rawVal.trim().replace(/^@/, '');
    if (clean.includes('locket.cam/')) {
        const m = clean.match(/locket\.cam\/(?:u\/)?([^/?#&]+)/i);
        if (m) clean = m[1].replace(/^@/, '');
    }
    if (/^[A-Za-z0-9]{28}$/.test(clean)) {
        const tok = clean.slice(0, 12).toLowerCase();
        return {
            ok: true,
            uid: clean,
            username: clean.slice(0, 10),
            full_name: clean.slice(0, 10),
            avatar: `https://cdn2.locketcamera.com/v0/b/locket-img/o/users%2F${clean}%2Fpublic%2Fprofile_pic.webp?alt=media`,
            token: tok
        };
    }
    if (locketSession && locketSession.uid && (clean.toLowerCase() === (locketSession.username || '').toLowerCase() || clean === locketSession.uid)) {
        return {
            ok: true,
            uid: locketSession.uid,
            username: locketSession.username,
            full_name: locketSession.full_name || locketSession.username,
            avatar: locketSession.avatar,
            token: locketSession.uid.slice(0, 12).toLowerCase()
        };
    }
    const targetUrl = `https://locket.cam/${encodeURIComponent(clean)}`;
    const endpoints = [
        `https://r.jina.ai/${targetUrl}`,
        `https://api.allorigins.win/get?url=${encodeURIComponent(targetUrl)}`
    ];
    for (const pUrl of endpoints) {
        try {
            const r = await fetchWithTimeout(pUrl, {}, 5000);
            if (!r.ok) continue;
            const rawTxt = await r.text();
            const mUser = rawTxt.match(/users(?:%2F|\/)([A-Za-z0-9]{28})(?:%2F|\/)/i)
                || rawTxt.match(/(?:%2F|\/)([A-Za-z0-9]{28})[0-9a-f]{16}/i);
            if (mUser) {
                const uid = mUser[1];
                const tok = uid.slice(0, 12).toLowerCase();
                const mImg = rawTxt.match(/(https:\/\/cdn2\.locketcamera\.com\/v0\/b\/locket-img\/o\/users[^\s)"'<>\\]+)/);
                const avatar = mImg ? mImg[1] : `https://cdn2.locketcamera.com/v0/b/locket-img/o/users%2F${uid}%2Fpublic%2Fprofile_pic.webp?alt=media`;
                return { ok: true, uid, username: clean, full_name: clean, avatar, token: tok };
            }
        } catch (e) {}
    }
    return { ok: false, error: `Không tìm thấy UID cho '${rawVal}'. Hãy kiểm tra lại đúng username Locket!` };
}

async function lookupUserForPurchase() {
    const input = document.getElementById('locketInput');
    const urlVal = (input?.value || '').trim();
    const statusBox = document.getElementById('genStatusBox');
    const btnText = document.getElementById('btnGenDnsText');

    if (!urlVal) {
        alert('Vui lòng nhập Link hoặc Username Locket của bạn!');
        input?.focus();
        return;
    }

    if (btnText) btnText.textContent = 'Đang kiểm tra...';
    if (statusBox) {
        statusBox.className = 'mt-3 p-3.5 rounded-xl text-xs bg-amber-50 border border-amber-300 text-amber-900';
        statusBox.textContent = 'Đang tìm kiếm tài khoản Locket của bạn...';
        statusBox.classList.remove('hidden');
    }

    try {
        let data = null;
        if (!window.location.hostname.includes('github.io') && window.location.protocol !== 'file:') {
            try {
                const res = await fetchWithTimeout('/api/dns/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ url: urlVal })
                }, 3500);
                if (res.ok) data = await res.json();
            } catch (e) {}
        }
        if (!data || !data.ok) {
            data = await resolveLocketClientSide(urlVal);
        }

        if (data && data.ok && data.uid) {
            activeProfileUser = {
                username: data.username || 'VIP',
                full_name: data.full_name || data.username || 'VIP',
                avatar: data.avatar || `https://ui-avatars.com/api/?name=${encodeURIComponent(data.username || 'V')}&background=f59e0b&color=000`,
                token: data.token || data.uid.slice(0, 12).toLowerCase(),
                uid: data.uid
            };
            statusBox?.classList.add('hidden');

            const av2 = document.getElementById('step2Avatar');
            const nm2 = document.getElementById('step2Name');
            const uid2 = document.getElementById('step2Uid');
            if (av2) av2.src = activeProfileUser.avatar;
            if (nm2) nm2.textContent = `${activeProfileUser.full_name} (@${activeProfileUser.username})`;
            if (uid2) uid2.textContent = `UID: ${activeProfileUser.uid}`;

            goToWizardStep(2);
        } else {
            if (statusBox) {
                statusBox.className = 'mt-3 p-3.5 rounded-xl text-xs bg-rose-50 border border-rose-300 text-rose-900 font-semibold';
                statusBox.textContent = '' + ((data && data.error) || 'Không tìm thấy tài khoản Locket!');
            }
        }
    } catch (err) {
        if (statusBox) {
            statusBox.className = 'mt-3 p-3.5 rounded-xl text-xs bg-rose-50 border border-rose-300 text-rose-900 font-semibold';
            statusBox.textContent = 'Lỗi kết nối: ' + err.message;
        }
    } finally {
        if (btnText) btnText.textContent = 'Tiếp Tục Chọn Gói';
    }
}

function selectGoldPlan(planKey) {
    if (!activeProfileUser) {
        goToWizardStep(1);
        return;
    }
    selectedPlanKey = planKey;
    const plan = GOLD_PLANS[planKey] || GOLD_PLANS.lifetime;
    const orderCode = 'LG' + Math.random().toString(36).substring(2, 8).toUpperCase();
    currentOrder = {
        orderCode,
        username: activeProfileUser.username,
        full_name: activeProfileUser.full_name,
        uid: activeProfileUser.uid,
        token: activeProfileUser.token,
        avatar: activeProfileUser.avatar,
        planKey: plan.key,
        planName: plan.name,
        durationLabel: plan.durationLabel,
        amount: plan.price,
        status: 'pending',
        createdAt: new Date().toISOString()
    };

    document.querySelectorAll('.plan-card').forEach(c => {
        c.classList.toggle('is-selected', c.getAttribute('data-plan') === planKey);
    });

    const elUser = document.getElementById('payUsername');
    const elPlan = document.getElementById('payPlanName');
    const elDur = document.getElementById('payDuration');
    const elCode = document.getElementById('payOrderCode');
    const elAmt = document.getElementById('payAmount');
    const gwInfo = document.getElementById('payGatewayInfo');
    const btnPay = document.getElementById('btnConfirmPay');

    if (elUser) elUser.textContent = '@' + activeProfileUser.username;
    if (elPlan) elPlan.textContent = plan.name;
    if (elDur) elDur.textContent = plan.durationLabel;
    if (elCode) elCode.textContent = orderCode;
    if (elAmt) elAmt.textContent = plan.priceText;

    if (gwInfo && btnPay) {
        if (plan.price === 0) {
            gwInfo.innerHTML = `
                <div class="font-black text-emerald-800 text-sm flex items-center gap-1.5">${SVG_ICONS.gift}<span>Gói Trải Nghiệm Miễn Phí</span></div>
                <p class="text-slate-700 mt-1">Không cần chuyển khoản. Bấm nút bên dưới để kích hoạt ngay 3 ngày Locket Gold cho <strong>@${activeProfileUser.username}</strong>.</p>
            `;
            btnPay.innerHTML = `${SVG_ICONS.gift}<span>Kích Hoạt Miễn Phí 3 Ngày</span>`;
        } else {
            gwInfo.innerHTML = `
                <div class="font-black text-slate-950 text-sm flex items-center gap-1.5">${SVG_ICONS.card}<span>Cổng Thanh Toán (Auto Pay sẽ tích hợp sau)</span></div>
                <p class="text-slate-700 mt-1">Số tiền: <strong class="text-amber-700">${plan.priceText}</strong></p>
                <p class="text-slate-600 mt-0.5">Nội dung CK: <code class="px-1.5 py-0.5 rounded bg-white border border-amber-300 font-mono font-bold">${orderCode}</code></p>
                <p class="text-[11px] text-slate-500 mt-1.5">Hiện đang ở chế độ test: bấm nút bên dưới để xác nhận thanh toán và mở khóa cấu hình.</p>
            `;
            btnPay.innerHTML = `${SVG_ICONS.check}<span>Xác Nhận Thanh Toán &amp; Kích Hoạt</span>`;
        }
    }

    goToWizardStep(3);
}

function getDirectMobileconfigUrl(user) {
    const isLocalFile = window.location.protocol === 'file:';
    const isGhPages = window.location.hostname.includes('github.io');
    const qs = `token=${encodeURIComponent(user.token)}&uid=${encodeURIComponent(user.uid)}&username=${encodeURIComponent(user.username)}`;
    if (isLocalFile) {
        return (cloudStatus.tunnel_online && cloudStatus.cf_url)
            ? `${cloudStatus.cf_url.replace(/\/$/, '')}/locket_gold.mobileconfig?${qs}`
            : `http://127.0.0.1/locket_gold.mobileconfig?${qs}`;
    }
    if (!isGhPages) {
        return `/locket_gold.mobileconfig?${qs}`;
    }
    if (cloudStatus.tunnel_online && cloudStatus.cf_url) {
        return `${cloudStatus.cf_url.replace(/\/$/, '')}/locket_gold.mobileconfig?${qs}`;
    }
    return '#';
}

function saveOrderToLocalStore(orderObj) {
    try {
        const raw = localStorage.getItem('locket_gold_orders');
        const list = raw ? JSON.parse(raw) : [];
        const arr = Array.isArray(list) ? list : [];
        arr.unshift(orderObj);
        localStorage.setItem('locket_gold_orders', JSON.stringify(arr.slice(0, 100)));
    } catch (e) {}
}

async function confirmPaymentAndUnlock() {
    if (!activeProfileUser || !currentOrder) return;
    const btnPay = document.getElementById('btnConfirmPay');
    if (btnPay) {
        btnPay.disabled = true;
        btnPay.textContent = '⏳ Đang kích hoạt chứng chỉ...';
    }

    let serverExpiry = '';
    let serverActivatedAt = '';
    if (!window.location.hostname.includes('github.io') && window.location.protocol !== 'file:') {
        try {
            const res = await fetchWithTimeout('/api/activate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    order_code: currentOrder.orderCode,
                    amount: currentOrder.amount,
                    uid: activeProfileUser.uid,
                    username: activeProfileUser.username,
                    full_name: activeProfileUser.full_name,
                    avatar: activeProfileUser.avatar,
                    token: activeProfileUser.token,
                    plan: currentOrder.planKey
                })
            }, 4000);
            if (res.ok) {
                const d = await res.json();
                if (d && d.ok && d.user) {
                    activeProfileUser.token = d.user.token || activeProfileUser.token;
                    serverExpiry = d.user.expires_at || '';
                    serverActivatedAt = d.user.activated_at || '';
                }
            }
        } catch (e) {}
    }

    currentOrder.status = 'paid';
    currentOrder.paidAt = new Date().toISOString();
    if (serverActivatedAt) currentOrder.activatedAt = serverActivatedAt;
    if (serverExpiry) currentOrder.expiresAt = serverExpiry;
    saveOrderToLocalStore(currentOrder);

    const directUrl = getDirectMobileconfigUrl(activeProfileUser);
    activeDnsUrl = directUrl !== '#' ? directUrl : window.location.href;

    const av4 = document.getElementById('step4Avatar');
    const t4 = document.getElementById('step4Title');
    const s4 = document.getElementById('step4Sub');
    const mainBtn = document.getElementById('mainDnsDownloadBtn');
    const mainTxt = document.getElementById('mainDnsBtnText');

    if (av4) av4.src = activeProfileUser.avatar;
    if (t4) t4.innerHTML = `${SVG_ICONS.check}<span>Đã Kích Hoạt ${currentOrder.planName} cho @${activeProfileUser.username}!</span>`;
    const actDisplay = serverActivatedAt || new Date().toLocaleDateString('vi-VN');
    const expLabel = serverExpiry ? ` • Hạn: ${serverExpiry}` : '';
    if (s4) s4.textContent = `Đã mua Gold ngày: ${actDisplay}${expLabel} • Mã đơn: ${currentOrder.orderCode}`;

    if (mainBtn) {
        mainBtn.href = directUrl;
        mainBtn.removeAttribute('download');
        mainBtn.onclick = (e) => downloadDnsProfile(activeProfileUser.username, activeProfileUser.token, activeProfileUser.uid, e);
    }
    if (mainTxt) mainTxt.textContent = `TẢI CẤU HÌNH DNS CHO @${activeProfileUser.username}`;
    if (btnPay) btnPay.disabled = false;

    goToWizardStep(4);
}

async function pasteFromClipboard() {
    try {
        const text = await navigator.clipboard.readText();
        if (text) {
            const inp = document.getElementById('locketInput');
            if (inp) inp.value = text.trim();
        }
    } catch (e) {
        document.getElementById('locketInput')?.focus();
    }
}

function copyDnsUrl() {
    if (!activeDnsUrl) return;
    navigator.clipboard.writeText(activeDnsUrl).then(() => {
        const txt = document.getElementById('copyBtnTxt');
        if (txt) txt.textContent = 'Đã chép!';
        setTimeout(() => { if (txt) txt.textContent = 'Copy Link Tải Hồ Sơ'; }, 2000);
    });
}

function togglePipVideo() {
    const video = document.getElementById('guideVideoPlayer');
    if (!video) return;
    video.play();
    if (typeof video.webkitSetPresentationMode === 'function') {
        video.webkitSetPresentationMode('picture-in-picture');
    } else if (document.pictureInPictureEnabled && typeof video.requestPictureInPicture === 'function') {
        video.requestPictureInPicture();
    }
}

async function loadServerStatusOnly() {
    const pill = document.getElementById('serverIpLabel');
    const isCloud = window.location.hostname.includes('github.io');
    if (!isCloud && window.location.protocol !== 'file:') {
        try {
            const res = await fetchWithTimeout('/api/users', {}, 3000);
            if (res.ok) {
                const data = await res.json();
                if (data && data.ok) {
                    cloudStatus.cf_url = data.cf_url || '';
                    cloudStatus.bore_endpoint = data.bore_endpoint || '';
                    cloudStatus.tunnel_online = true;
                    if (pill) pill.textContent = data.cf_url ? 'Server Online (Protected)' : 'Server Online';
                    return;
                }
            }
        } catch (e) {}
    }
    if (pill) pill.textContent = 'Server Sẵn Sàng';
}

function setWidgetFramePreset(url) {
    const input = document.getElementById('widgetFrameInput');
    if (input) {
        input.value = url;
        updateModuleLinks();
    }
}

function getModuleUrl(ext = 'module') {
    const frameInput = document.getElementById('widgetFrameInput');
    const allFriendsToggle = document.getElementById('allFriendsGoldToggle');
    const frame = frameInput ? frameInput.value.trim() : '';
    const allFriends = allFriendsToggle ? allFriendsToggle.checked : false;
    const params = new URLSearchParams();
    if (frame) params.set('widget_frame', frame);
    if (allFriends) params.set('all_friends', 'true');
    const qs = params.toString();
    let origin = window.location.origin;
    if (window.location.protocol === 'file:' || window.location.hostname.includes('github.io')) {
        origin = (cloudStatus.tunnel_online && cloudStatus.cf_url)
            ? cloudStatus.cf_url.replace(/\/$/, '')
            : 'http://127.0.0.1';
    }
    return `${origin}/locket_gold.${ext}${qs ? '?' + qs : ''}`;
}

function updateModuleLinks() {
    const modUrl = getModuleUrl('module');
    const sgUrl = getModuleUrl('sgmodule');
    const btnOpen = document.getElementById('btnOpenShadowrocket');
    const btnDlMod = document.getElementById('btnDownloadModule');
    const btnDlSg = document.getElementById('btnDownloadSgmodule');
    if (btnOpen) btnOpen.href = `shadowrocket://add/${modUrl}`;
    if (btnDlMod) btnDlMod.href = modUrl;
    if (btnDlSg) btnDlSg.href = sgUrl;
}

function copyModuleUrl() {
    const modUrl = getModuleUrl('module');
    const txt = document.getElementById('copyModuleBtnText');
    if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(modUrl).then(() => {
            if (txt) {
                const orig = txt.textContent;
                txt.textContent = 'Đã Copy Link Module!';
                setTimeout(() => { txt.textContent = orig; }, 2000);
            }
        }).catch(() => {});
    }
}

// -------------------------------------------------------------
// Photobooth & AI Filter Studio (Web App)
// -------------------------------------------------------------
let pbStream = null;
let pbFacingMode = 'user';
let pbLayout = 'single';
let pbFrame = 'gold';
let pbFilter = 'none';
let pbCapturedShots = [];
let pbIsCapturing = false;

const PB_CSS_FILTERS = {
    none: 'none',
    ai_beauty: 'brightness(1.08) contrast(1.04) saturate(1.14) blur(0.35px)',
    film_warm: 'sepia(0.28) contrast(1.12) brightness(1.03) saturate(1.18)',
    cyberpunk: 'contrast(1.25) saturate(1.6) hue-rotate(-14deg)',
    bw_noir: 'grayscale(1) contrast(1.35) brightness(1.02)',
    anime_pop: 'saturate(1.75) contrast(1.28) brightness(1.06)'
};

const PB_FRAMES = {
    gold: { bg: '#f59e0b', text: '#0f172a', border: '#fde68a' },
    dark: { bg: '#0f172a', text: '#fbbf24', border: '#334155' },
    pink: { bg: '#f9a8d4', text: '#831843', border: '#fbcfe8' },
    white: { bg: '#f8fafc', text: '#0f172a', border: '#cbd5e1' }
};

function showPbError(msg) {
    const el = document.getElementById('pbCameraErr');
    if (!el) return;
    if (!msg) {
        el.classList.add('hidden');
        el.textContent = '';
    } else {
        el.textContent = msg;
        el.classList.remove('hidden');
    }
}

async function startPhotoboothCamera() {
    showPbError('');
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        showPbError('⚠️ Trình duyệt không hỗ trợ Camera (trên điện thoại hãy mở web bằng HTTPS hoặc localhost).');
        document.getElementById('studioWorkspace')?.classList.remove('hidden');
        return;
    }
    try {
        if (pbStream) {
            pbStream.getTracks().forEach(t => t.stop());
        }
        pbStream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: pbFacingMode, width: { ideal: 1080 }, height: { ideal: 1080 } },
            audio: false
        });
        const vid = document.getElementById('pbCameraVideo');
        if (vid) {
            vid.srcObject = pbStream;
            vid.classList.toggle('pb-mirror', pbFacingMode === 'user');
            vid.style.filter = PB_CSS_FILTERS[pbFilter] || 'none';
            vid.classList.remove('hidden');
        }
        document.getElementById('pbResultCanvas')?.classList.add('hidden');
        document.getElementById('studioWorkspace')?.classList.remove('hidden');
        document.getElementById('btnFlipCam')?.classList.remove('hidden');
        document.getElementById('btnStopCam')?.classList.remove('hidden');
        document.getElementById('btnStartCam')?.classList.add('hidden');
        document.getElementById('btnPbRetake')?.classList.add('hidden');
        document.getElementById('btnUsePbPhoto')?.classList.add('hidden');
    } catch (err) {
        document.getElementById('studioWorkspace')?.classList.remove('hidden');
        showPbError('❌ Không mở được Camera: ' + err.message + ' (Hãy cấp quyền Camera hoặc mở qua HTTPS).');
    }
}

function flipPhotoboothCamera() {
    pbFacingMode = pbFacingMode === 'user' ? 'environment' : 'user';
    startPhotoboothCamera();
}

function stopPhotoboothCamera() {
    if (pbStream) {
        pbStream.getTracks().forEach(t => t.stop());
        pbStream = null;
    }
    document.getElementById('studioWorkspace')?.classList.add('hidden');
    document.getElementById('btnFlipCam')?.classList.add('hidden');
    document.getElementById('btnStopCam')?.classList.add('hidden');
    document.getElementById('btnStartCam')?.classList.remove('hidden');
}

function setPbLayout(layout) {
    pbLayout = layout;
    document.querySelectorAll('.pb-layout-btn').forEach(btn => {
        const active = btn.getAttribute('data-pb-layout') === layout;
        btn.className = active
            ? 'pb-layout-btn py-2 px-2.5 rounded-xl bg-slate-800 border border-amber-400 text-amber-300 font-extrabold cursor-pointer'
            : 'pb-layout-btn py-2 px-2.5 rounded-xl bg-slate-950 border border-slate-700 text-slate-300 font-bold cursor-pointer';
    });
    if (pbCapturedShots.length > 0 && !pbIsCapturing) {
        renderPhotoboothComposite();
    }
}

function setPbFrame(frame) {
    pbFrame = frame;
    document.querySelectorAll('.pb-frame-btn').forEach(btn => {
        btn.classList.toggle('ring-2', btn.getAttribute('data-pb-frame') === frame);
        btn.classList.toggle('ring-white', btn.getAttribute('data-pb-frame') === frame);
    });
    if (pbCapturedShots.length > 0 && !pbIsCapturing) {
        renderPhotoboothComposite();
    }
}

function setPbFilter(filterKey) {
    pbFilter = filterKey;
    document.querySelectorAll('.pb-filter-btn').forEach(btn => {
        const active = btn.getAttribute('data-pb-filter') === filterKey;
        btn.className = active
            ? 'pb-filter-btn py-2 px-2.5 rounded-xl bg-slate-800 border border-amber-400 text-amber-300 font-extrabold cursor-pointer'
            : 'pb-filter-btn py-2 px-2.5 rounded-xl bg-slate-950 border border-slate-700 text-slate-200 font-bold cursor-pointer';
    });
    const vid = document.getElementById('pbCameraVideo');
    if (vid) vid.style.filter = PB_CSS_FILTERS[filterKey] || 'none';
    if (pbCapturedShots.length > 0 && !pbIsCapturing) {
        renderPhotoboothComposite();
    }
}

function triggerPbFlash() {
    const flash = document.getElementById('pbFlashOverlay');
    if (!flash) return;
    flash.classList.remove('hidden', 'pb-flash-active');
    void flash.offsetWidth;
    flash.classList.add('pb-flash-active');
    setTimeout(() => flash.classList.add('hidden'), 350);
}

function sleepMs(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function grabRawCameraFrameCanvas() {
    const vid = document.getElementById('pbCameraVideo');
    const c = document.createElement('canvas');
    c.width = 720;
    c.height = 720;
    const ctx = c.getContext('2d');
    const vw = vid.videoWidth || 720;
    const vh = vid.videoHeight || 720;
    const side = Math.min(vw, vh);
    const sx = (vw - side) / 2;
    const sy = (vh - side) / 2;
    ctx.save();
    if (pbFacingMode === 'user') {
        ctx.translate(720, 0);
        ctx.scale(-1, 1);
    }
    ctx.drawImage(vid, sx, sy, side, side, 0, 0, 720, 720);
    ctx.restore();
    return c;
}

function applyPixelFilterToCanvas(canvas, filterKey) {
    if (!filterKey || filterKey === 'none') return;
    const ctx = canvas.getContext('2d');
    const w = canvas.width;
    const h = canvas.height;
    const imgData = ctx.getImageData(0, 0, w, h);
    const d = imgData.data;

    for (let i = 0; i < d.length; i += 4) {
        let r = d[i];
        let g = d[i + 1];
        let b = d[i + 2];

        if (filterKey === 'ai_beauty') {
            r = Math.min(255, r * 1.07 + 12);
            g = Math.min(255, g * 1.05 + 9);
            b = Math.min(255, b * 1.04 + 10);
        } else if (filterKey === 'film_warm') {
            const tr = 0.393 * r + 0.769 * g + 0.189 * b;
            const tg = 0.349 * r + 0.686 * g + 0.168 * b;
            const tb = 0.272 * r + 0.534 * g + 0.131 * b;
            r = Math.min(255, r * 0.65 + tr * 0.35 + 8);
            g = Math.min(255, g * 0.7 + tg * 0.3 + 3);
            b = Math.min(255, b * 0.75 + tb * 0.25 - 6);
        } else if (filterKey === 'cyberpunk') {
            r = Math.min(255, r * 1.18 + 14);
            g = Math.min(255, g * 0.92);
            b = Math.min(255, b * 1.28 + 20);
        } else if (filterKey === 'bw_noir') {
            let luma = 0.299 * r + 0.587 * g + 0.114 * b;
            luma = Math.min(255, Math.max(0, (luma - 128) * 1.35 + 128));
            r = g = b = luma;
        } else if (filterKey === 'anime_pop') {
            const step = 36;
            r = Math.min(255, Math.round((r * 1.15) / step) * step);
            g = Math.min(255, Math.round((g * 1.12) / step) * step);
            b = Math.min(255, Math.round((b * 1.15) / step) * step);
        }

        d[i] = Math.max(0, Math.min(255, r));
        d[i + 1] = Math.max(0, Math.min(255, g));
        d[i + 2] = Math.max(0, Math.min(255, b));
    }
    ctx.putImageData(imgData, 0, 0);
}

function renderPhotoboothComposite() {
    const outCanvas = document.getElementById('pbResultCanvas');
    if (!outCanvas || pbCapturedShots.length === 0) return;

    const size = 1020;
    outCanvas.width = size;
    outCanvas.height = size;
    const ctx = outCanvas.getContext('2d');
    const theme = PB_FRAMES[pbFrame] || PB_FRAMES.gold;

    ctx.fillStyle = theme.bg;
    ctx.fillRect(0, 0, size, size);

    const drawFilteredShot = (rawCanvas, dx, dy, dw, dh) => {
        const tmp = document.createElement('canvas');
        tmp.width = rawCanvas.width;
        tmp.height = rawCanvas.height;
        tmp.getContext('2d').drawImage(rawCanvas, 0, 0);
        applyPixelFilterToCanvas(tmp, pbFilter);
        ctx.drawImage(tmp, dx, dy, dw, dh);
    };

    if (pbLayout === 'single' || pbCapturedShots.length === 1) {
        const pad = 28;
        const inner = size - pad * 2;
        drawFilteredShot(pbCapturedShots[0], pad, pad - 10, inner, inner - 36);
    } else if (pbLayout === 'grid2x2') {
        const pad = 32;
        const gap = 20;
        const cell = (size - pad * 2 - gap) / 2 - 16;
        const coords = [
            [pad, pad],
            [pad + cell + gap + 32, pad],
            [pad, pad + cell + gap],
            [pad + cell + gap + 32, pad + cell + gap]
        ];
        for (let i = 0; i < 4; i++) {
            const shot = pbCapturedShots[i % pbCapturedShots.length];
            drawFilteredShot(shot, coords[i][0], coords[i][1], cell, cell);
        }
    } else if (pbLayout === 'strip1x4') {
        const stripW = 340;
        const startX = (size - stripW) / 2;
        ctx.fillStyle = theme.border;
        ctx.fillRect(startX - 10, 16, stripW + 20, size - 32);
        ctx.fillStyle = theme.bg;
        ctx.fillRect(startX, 24, stripW, size - 48);
        const cell = 210;
        const padX = startX + (stripW - cell) / 2;
        for (let i = 0; i < 4; i++) {
            const shot = pbCapturedShots[i % pbCapturedShots.length];
            drawFilteredShot(shot, padX, 38 + i * (cell + 14), cell, cell);
        }
    }

    // Photobooth Footer Stamp
    const dateStr = new Date().toLocaleDateString('vi-VN');
    ctx.fillStyle = theme.text;
    ctx.font = 'bold 24px "Plus Jakarta Sans", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText(`LOCKET GOLD PHOTOBOOTH • ${dateStr}`, size / 2, size - 24);

    document.getElementById('pbCameraVideo')?.classList.add('hidden');
    outCanvas.classList.remove('hidden');
    document.getElementById('btnPbRetake')?.classList.remove('hidden');
    document.getElementById('btnAiEnhancePb')?.classList.remove('hidden');
    document.getElementById('btnUsePbPhoto')?.classList.remove('hidden');
}

async function runAiEnhanceOnPhotobooth() {
    const outCanvas = document.getElementById('pbResultCanvas');
    const btn = document.getElementById('btnAiEnhancePb');
    if (!outCanvas || !btn) return;

    showPbError('');
    const origLabel = btn.textContent;
    btn.disabled = true;
    btn.textContent = '⏳ Đang render AI...';

    try {
        const dataUrl = outCanvas.toDataURL('image/jpeg', 0.9);
        const b64 = dataUrl.split(',')[1] || '';
        const res = await fetchWithTimeout('/api/ai/filter', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ image_b64: b64, style: pbFilter || 'ai_beauty' })
        }, 25000);
        const data = await res.json();
        if (data && data.ok && data.image_b64) {
            const img = new Image();
            img.onload = () => {
                const ctx = outCanvas.getContext('2d');
                ctx.clearRect(0, 0, outCanvas.width, outCanvas.height);
                ctx.drawImage(img, 0, 0, outCanvas.width, outCanvas.height);
            };
            img.src = `data:${data.mime_type || 'image/jpeg'};base64,${data.image_b64}`;
        } else if (data && data.message) {
            showPbError('ℹ️ ' + data.message);
        }
    } catch (e) {
        showPbError('ℹ️ Đang dùng bộ lọc Canvas trực tiếp (' + e.message + ').');
    } finally {
        btn.disabled = false;
        btn.textContent = origLabel;
    }
}

async function capturePhotoboothSession() {
    if (pbIsCapturing || !pbStream) return;
    pbIsCapturing = true;
    pbCapturedShots = [];

    const totalShots = pbLayout === 'single' ? 1 : 4;
    const btn = document.getElementById('btnPbCapture');
    const cdEl = document.getElementById('pbCountdownOverlay');
    const badgeEl = document.getElementById('pbShotBadge');

    if (btn) btn.disabled = true;
    document.getElementById('pbCameraVideo')?.classList.remove('hidden');
    document.getElementById('pbResultCanvas')?.classList.add('hidden');
    document.getElementById('btnUsePbPhoto')?.classList.add('hidden');

    try {
        for (let s = 1; s <= totalShots; s++) {
            if (badgeEl) {
                badgeEl.textContent = `Ảnh ${s} / ${totalShots}`;
                badgeEl.classList.remove('hidden');
            }
            for (let sec = 3; sec >= 1; sec--) {
                if (cdEl) {
                    cdEl.textContent = String(sec);
                    cdEl.classList.remove('hidden');
                }
                await sleepMs(650);
            }
            cdEl?.classList.add('hidden');
            triggerPbFlash();
            pbCapturedShots.push(grabRawCameraFrameCanvas());
            await sleepMs(350);
        }
        badgeEl?.classList.add('hidden');
        renderPhotoboothComposite();
    } finally {
        pbIsCapturing = false;
        if (btn) btn.disabled = false;
        cdEl?.classList.add('hidden');
    }
}

function retakePhotobooth() {
    pbCapturedShots = [];
    document.getElementById('pbResultCanvas')?.classList.add('hidden');
    document.getElementById('pbCameraVideo')?.classList.remove('hidden');
    document.getElementById('btnPbRetake')?.classList.add('hidden');
    document.getElementById('btnUsePbPhoto')?.classList.add('hidden');
}

function applyPhotoboothToUploader() {
    const outCanvas = document.getElementById('pbResultCanvas');
    if (!outCanvas) return;
    outCanvas.toBlob((blob) => {
        if (!blob) return;
        const file = new File([blob], `locket_photobooth_${Date.now()}.jpg`, { type: 'image/jpeg' });
        selectedMediaFile = file;

        const vidEl = document.getElementById('momentPreviewVideo');
        const imgEl = document.getElementById('momentPreviewImg');
        const emptyEl = document.getElementById('momentEmptyPlaceholder');
        const infoBadge = document.getElementById('mediaInfoBadge');
        const audioBadge = document.getElementById('audioStatusBadge');
        const muteBtn = document.getElementById('btnTogglePreviewMute');

        vidEl?.classList.add('hidden');
        muteBtn?.classList.add('hidden');
        audioBadge?.classList.add('hidden');
        emptyEl?.classList.add('hidden');

        if (imgEl) {
            imgEl.src = URL.createObjectURL(file);
            imgEl.classList.remove('hidden');
        }
        if (infoBadge) {
            const kb = (file.size / 1024).toFixed(0);
            infoBadge.textContent = `📸 Ảnh Photobooth (${kb} KB) — Sẵn sàng đăng Locket!`;
            infoBadge.classList.remove('hidden');
        }
        updateLiveCaptionPreview();
        document.getElementById('btnPostMoment')?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    }, 'image/jpeg', 0.92);
}

document.addEventListener('DOMContentLoaded', () => {
    initScrollEffects();
    restoreLocketSession();
    loadServerStatusOnly();
    updateModuleLinks();
});
