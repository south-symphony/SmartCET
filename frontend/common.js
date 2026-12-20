// SmartCET 公共脚本：全局常量与工具函数（各页面统一引入，避免重复）

// 前端页面已由 FastAPI 统一托管（http://127.0.0.1:8000），接口与页面同源，无需写死主机端口
const BASE_URL = "";

function escapeHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
}

// 范文分段：有换行就原样保留；一整段则按句子切成约 3 段
function formatParagraphs(text) {
    if (!text) return '';
    if (/\n/.test(text)) return text;
    const sentences = String(text).split(/(?<=[.!?])\s+/).filter(s => s.trim());
    if (sentences.length <= 3) return text;
    const perPara = Math.ceil(sentences.length / 3);
    const paras = [];
    for (let i = 0; i < sentences.length; i += perPara) {
        paras.push(sentences.slice(i, i + perPara).join(' '));
    }
    return paras.join('\n\n');
}

function getUserInfo() {
    try {
        return JSON.parse(localStorage.getItem('userInfo') || 'null');
    } catch (e) {
        return null;
    }
}

// 统一请求封装：自动携带登录 Token；收到 401 时清除登录态并跳回登录页
function authFetch(url, options) {
    const opts = Object.assign({}, options || {});
    opts.headers = Object.assign({}, opts.headers || {});
    const userInfo = getUserInfo();
    if (userInfo && userInfo.token) {
        opts.headers['Authorization'] = 'Bearer ' + userInfo.token;
    }
    return fetch(url, opts).then(res => {
        if (res.status === 401) {
            localStorage.removeItem('userInfo');
            alert('登录已过期，请重新登录');
            window.location.href = 'login.html';
        }
        return res;
    });
}

// 往年四六级作文真题（常见话题）
const WRITING_TOPICS = {
    CET4: [
        "The Importance of Reading Classics",
        "How to Succeed in a Job Interview",
        "Nothing Succeeds Without a Strong Will",
        "Online Shopping",
        "Reduce Waste on Campus",
        "The Importance of Teamwork",
        "How to Keep Healthy",
        "Protecting the Environment",
    ],
    CET6: [
        "The Impact of the Internet on Interpersonal Communication",
        "The Way to Success",
        "The Digital Age and Our Life",
        "On Innovation",
        "How to Balance Work and Leisure",
        "My View on University Ranking",
        "The Importance of Mutual Understanding",
        "The Impact of AI on Society",
    ]
};

function pickTopic(level) {
    const list = WRITING_TOPICS[level] || WRITING_TOPICS.CET4;
    return list[Math.floor(Math.random() * list.length)];
}