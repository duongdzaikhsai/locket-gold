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
        void active.offsetWidth; // trigger reflow cho animation chạy lại
        active.classList.add('morph-in');
    }
}

async function lookupUserForPurchase() {
    const input = document.getElementById('locketInput');
    const val = (input?.value || '').trim().replace(/^@/, '');
    const statusBox = document.getElementById('genStatusBox');
    
    if (!val) return alert('Nhập username Locket đi boss!');
    
    statusBox.className = 'p-3 rounded-xl text-xs font-bold text-center bg-amber-500/20 text-amber-300 border border-amber-500/30';
    statusBox.textContent = 'Đang kiểm tra server...';
    statusBox.classList.remove('hidden');

    try {
        const res = await fetch('/api/users');
        if (!res.ok) throw new Error('Lỗi kết nối API');
        const data = await res.json();
        const users = data.users || [];
        
        // Tìm xem user này đã được kích hoạt trong DB chưa
        const existingUser = users.find(u => u.username.toLowerCase() === val.toLowerCase());

        if (existingUser) {
            // Đã có Gold -> Hiện nút tải luôn
            document.getElementById('agUsername').textContent = '@' + existingUser.username;
            const dlUrl = `/locket_gold.mobileconfig?token=${encodeURIComponent(existingUser.token)}&uid=${encodeURIComponent(existingUser.uid)}&username=${encodeURIComponent(existingUser.username)}`;
            document.getElementById('btnDownloadAgain').href = dlUrl;
            showStep('stepAlreadyGold');
        } else {
            // Chưa có -> Cho chọn gói
            activeProfileUser = { username: val };
            showStep('stepPlans');
        }
    } catch (e) {
        statusBox.className = 'p-3 rounded-xl text-xs font-bold text-center bg-rose-500/20 text-rose-300 border border-rose-500/30';
        statusBox.textContent = 'Lỗi: Không thể kết nối đến server!';
    }
}

function selectGoldPlan(planKey) {
    selectedPlanKey = planKey;
    const plan = GOLD_PLANS[planKey] || GOLD_PLANS.lifetime;
    const orderCode = 'LG' + Math.random().toString(36).substring(2, 8).toUpperCase();
    
    currentOrder = {
        orderCode,
        username: activeProfileUser.username,
        planKey: plan.key,
        amount: plan.price
    };

    document.getElementById('payUser').textContent = '@' + activeProfileUser.username;
    document.getElementById('payPlan').textContent = plan.name;
    document.getElementById('payCode').textContent = orderCode;
    
    const btnPay = document.getElementById('btnConfirmPay');
    if(plan.price === 0) {
         btnPay.textContent = 'Kích Hoạt Miễn Phí 3 Ngày';
    } else {
         btnPay.textContent = `Xác Nhận Thanh Toán (${plan.priceText})`;
    }

    document.querySelectorAll('.plan-card').forEach(c => {
        c.classList.toggle('is-selected', c.getAttribute('data-plan') === planKey);
    });

    showStep('stepPay');
}

async function confirmPaymentAndUnlock() {
    if (!activeProfileUser || !currentOrder) return;
    const btn = document.getElementById('btnConfirmPay');
    btn.disabled = true;
    btn.textContent = 'Đang kích hoạt...';

    try {
        // Gọi API kích hoạt lên VPS
        const res = await fetch('/api/activate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                order_code: currentOrder.orderCode,
                amount: currentOrder.amount,
                username: activeProfileUser.username,
                plan: currentOrder.planKey
            })
        });
        
        if (res.ok) {
            const d = await res.json();
            if (d && d.ok && d.user) {
                // Thành công -> Show nút tải
                const dlUrl = `/locket_gold.mobileconfig?token=${encodeURIComponent(d.user.token)}&uid=${encodeURIComponent(d.user.uid)}&username=${encodeURIComponent(d.user.username)}`;
                document.getElementById('btnDownloadFinal').href = dlUrl;
                showStep('stepSuccess');
            } else {
                alert('Lỗi kích hoạt: ' + (d.error || 'Không xác định'));
                btn.disabled = false;
                btn.textContent = 'Thử lại';
            }
        } else {
            alert('Lỗi server HTTP: ' + res.status);
            btn.disabled = false;
            btn.textContent = 'Thử lại';
        }
    } catch (e) {
        alert('Lỗi kết nối mạng!');
        btn.disabled = false;
        btn.textContent = 'Thử lại';
    }
}
