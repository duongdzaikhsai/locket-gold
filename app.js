const API_BASE = ''; // Để trống nếu web chạy trên VPS, nếu chạy Vercel thì điền 'https://locket.daiduong.baby'
let activeProfileUser = null;
let selectedPlanKey = 'lifetime';
let currentOrder = null;

const GOLD_PLANS = {
    free_3d: { key: 'free_3d', name: 'Dùng Thử 3 Ngày', price: 0, priceText: 'Miễn phí' },
    '1_year': { key: '1_year', name: 'Gói 1 Năm', price: 49000, priceText: '49.000đ' },
    lifetime: { key: 'lifetime', name: 'Vĩnh Viễn', price: 99000, priceText: '99.000đ' }
};

function resetFlow() {
    document.getElementById('locketInput').value = '';
    showStep('stepLookup');
    document.getElementById('genStatusBox').classList.add('hidden');
}

function showStep(stepId) {
    ['stepLookup', 'stepAlreadyGold', 'stepPlans', 'stepPay', 'stepSuccess'].forEach(id => {
        const el = document.getElementById(id);
        if (el) el.classList.add('hidden');
    });
    const active = document.getElementById(stepId);
    if (active) {
        active.classList.remove('hidden');
        active.classList.remove('morph-in');
        void active.offsetWidth;
        active.classList.add('morph-in');
    }
}

// Hàm tự động lấy UID từ Username Locket
async function resolveLocketClientSide(rawVal) {
    let clean = rawVal.trim().replace(/^@/, '');
    // Giả lập nếu nhập đúng UID
    if (/^[A-Za-z0-9]{28}$/.test(clean)) {
        const tok = clean.slice(0, 12).toLowerCase();
        return { ok: true, uid: clean, username: clean.slice(0, 10), full_name: clean.slice(0, 10), token: tok };
    }
    const targetUrl = `https://locket.cam/${encodeURIComponent(clean)}`;
    const endpoints = [
        `https://r.jina.ai/${targetUrl}`,
        `https://api.allorigins.win/get?url=${encodeURIComponent(targetUrl)}`
    ];
    for (const pUrl of endpoints) {
        try {
            const r = await fetch(pUrl);
            if (!r.ok) continue;
            const rawTxt = await r.text();
            const mUser = rawTxt.match(/users(?:%2F|\/)([A-Za-z0-9]{28})(?:%2F|\/)/i) || rawTxt.match(/(?:%2F|\/)([A-Za-z0-9]{28})[0-9a-f]{16}/i);
            if (mUser) {
                const uid = mUser[1];
                return { ok: true, uid, username: clean, full_name: clean, token: uid.slice(0, 12).toLowerCase() };
            }
        } catch (e) {}
    }
    return { ok: false };
}

async function lookupUserForPurchase() {
    const input = document.getElementById('locketInput');
    const val = (input?.value || '').trim().replace(/^@/, '');
    const statusBox = document.getElementById('genStatusBox');
    
    if (!val) return alert('Nhập username Locket đi boss!');
    
    statusBox.className = 'p-3 rounded-xl text-xs font-bold text-center bg-amber-500/20 text-amber-300 border border-amber-500/30';
    statusBox.textContent = 'Đang tìm UID và kiểm tra server...';
    statusBox.classList.remove('hidden');

    try {
        // 1. Check trên server xem có trong Database chưa
        const res = await fetch(`${API_BASE}/api/users`);
        const data = res.ok ? await res.json() : { users: [] };
        const users = data.users || [];
        const existingUser = users.find(u => u.username.toLowerCase() === val.toLowerCase());

        if (existingUser) {
            document.getElementById('agUsername').textContent = '@' + existingUser.username;
            const dlUrl = `${API_BASE}/locket_gold.mobileconfig?token=${encodeURIComponent(existingUser.token)}&uid=${encodeURIComponent(existingUser.uid)}&username=${encodeURIComponent(existingUser.username)}`;
            document.getElementById('btnDownloadAgain').href = dlUrl;
            showStep('stepAlreadyGold');
        } else {
            // 2. Nếu chưa có, tự động resolve UID từ Locket
            const resolveData = await resolveLocketClientSide(val);
            if (!resolveData.ok) {
                statusBox.className = 'p-3 rounded-xl text-xs font-bold text-center bg-rose-500/20 text-rose-300 border border-rose-500/30';
                statusBox.textContent = 'Không tìm thấy UID của username này!';
                return;
            }
            activeProfileUser = { username: val, uid: resolveData.uid, token: resolveData.token };
            statusBox.classList.add('hidden');
            showStep('stepPlans');
        }
    } catch (e) {
        statusBox.className = 'p-3 rounded-xl text-xs font-bold text-center bg-rose-500/20 text-rose-300 border border-rose-500/30';
        statusBox.textContent = 'Lỗi kết nối đến server VPS!';
    }
}

function selectGoldPlan(planKey) {
    selectedPlanKey = planKey;
    const plan = GOLD_PLANS[planKey] || GOLD_PLANS.lifetime;
    const orderCode = 'LG' + Math.random().toString(36).substring(2, 8).toUpperCase();
    
    currentOrder = { orderCode, username: activeProfileUser.username, planKey: plan.key, amount: plan.price };

    document.getElementById('payUser').textContent = '@' + activeProfileUser.username;
    document.getElementById('payPlan').textContent = plan.name;
    document.getElementById('payCode').textContent = orderCode;
    
    const btnPay = document.getElementById('btnConfirmPay');
    btnPay.textContent = plan.price === 0 ? 'Kích Hoạt Miễn Phí 3 Ngày' : `Xác Nhận Thanh Toán (${plan.priceText})`;
    document.querySelectorAll('.plan-card').forEach(c => c.classList.toggle('is-selected', c.getAttribute('data-plan') === planKey));
    showStep('stepPay');
}

async function confirmPaymentAndUnlock() {
    if (!activeProfileUser || !currentOrder) return;
    const btn = document.getElementById('btnConfirmPay');
    btn.disabled = true;
    btn.textContent = 'Đang kích hoạt...';

    try {
        // Gửi đầy đủ UID, Token, Username lên server
        const res = await fetch(`${API_BASE}/api/activate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                order_code: currentOrder.orderCode,
                amount: currentOrder.amount,
                uid: activeProfileUser.uid,
                token: activeProfileUser.token,
                username: activeProfileUser.username,
                plan: currentOrder.planKey
            })
        });
        
        if (res.ok) {
            const d = await res.json();
            if (d && d.ok && d.user) {
                const dlUrl = `${API_BASE}/locket_gold.mobileconfig?token=${encodeURIComponent(d.user.token)}&uid=${encodeURIComponent(d.user.uid)}&username=${encodeURIComponent(d.user.username)}`;
                document.getElementById('btnDownloadFinal').href = dlUrl;
                showStep('stepSuccess');
            } else {
                alert('Lỗi kích hoạt: ' + (d.error || 'Server báo lỗi!'));
                btn.disabled = false;
                btn.textContent = 'Thử lại';
            }
        } else {
            // Bắt lỗi 400 ở đây
            const errText = await res.text();
            alert(`Lỗi HTTP ${res.status}: Server từ chối yêu cầu. Có thể do mày chưa cập nhật code server.py mới nhất!`);
            btn.disabled = false;
            btn.textContent = 'Thử lại';
        }
    } catch (e) {
        alert('Lỗi kết nối mạng!');
        btn.disabled = false;
        btn.textContent = 'Thử lại';
    }
}
