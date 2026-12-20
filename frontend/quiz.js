// 单词学习 / 单词复习共用答题逻辑（两个页面只在文案与模式上有差异，逻辑统一维护在这里）

const LETTERS = ["A", "B", "C", "D"];
let QUIZ_CONFIG = {};
let QUESTIONS = [];
let currentIndex = 0;
let answers = [];

// 入口：页面引入本文件后调用 initQuizPage({mode: 'new'|'review', emptyText, allRightText})
function initQuizPage(cfg) {
    QUIZ_CONFIG = cfg || {};
    const userInfo = getUserInfo();
    if (!userInfo) {
        alert('请先登录');
        window.location.href = 'login.html';
        return;
    }
    // 默认选中用户备考目标等级
    document.getElementById('targetLevel').value = userInfo.target_level || 'CET4';
    loadQuestions();
}

function loadQuestions() {
    const userInfo = getUserInfo();
    const level = document.getElementById('targetLevel').value;
    document.getElementById('formCard').style.display = 'block';
    document.getElementById('resultCard').style.display = 'none';
    document.getElementById('emptyCard').style.display = 'none';
    document.getElementById('questionText').innerText = '题目加载中...';
    document.getElementById('optionList').innerHTML = '';

    authFetch(`${BASE_URL}/api/word/quiz?level=${level}&mode=${QUIZ_CONFIG.mode}`)
        .then(res => res.json())
        .then(data => {
            if (data.code === 0 && data.data && data.data.questions && data.data.questions.length > 0) {
                QUESTIONS = data.data.questions;
                resetQuiz();
            } else {
                showEmpty(QUIZ_CONFIG.emptyText || '暂无可练习的单词');
            }
        })
        .catch(() => showEmpty('题目加载失败，请检查后端服务是否启动'));
}

function showEmpty(text) {
    document.getElementById('formCard').style.display = 'none';
    document.getElementById('resultCard').style.display = 'none';
    document.getElementById('emptyCard').style.display = 'block';
    document.getElementById('emptyText').innerText = text;
}

function resetQuiz() {
    currentIndex = 0;
    answers = new Array(QUESTIONS.length).fill(null);
    renderQuestion();
}

function renderQuestion() {
    const q = QUESTIONS[currentIndex];
    const total = QUESTIONS.length;
    document.getElementById('progressText').innerText = `第 ${currentIndex + 1} / ${total} 题`;
    document.getElementById('progressInner').style.width = `${((currentIndex + 1) / total) * 100}%`;
    document.getElementById('questionText').innerText = q.question;

    const list = document.getElementById('optionList');
    list.innerHTML = '';
    q.options.forEach((opt, i) => {
        const btn = document.createElement('button');
        let cls = 'option-btn';
        if (answers[currentIndex] !== null) {
            if (i === q.answer) cls += ' correct';
            else if (i === answers[currentIndex]) cls += ' wrong';
        }
        btn.className = cls;
        btn.innerHTML = `<span class="letter">${LETTERS[i]}</span><span>${escapeHtml(opt)}</span>`;
        btn.onclick = () => selectOption(i);
        list.appendChild(btn);
    });

    document.getElementById('prevBtn').disabled = currentIndex === 0;
    const nextBtn = document.getElementById('nextBtn');
    nextBtn.innerText = currentIndex === total - 1 ? '提交本组练习' : '下一题';
}

function selectOption(i) {
    if (answers[currentIndex] !== null) return;
    answers[currentIndex] = i;
    renderQuestion();
}

function goPrev() {
    if (currentIndex > 0) {
        currentIndex--;
        renderQuestion();
    }
}

function goNext() {
    if (answers[currentIndex] === null) {
        alert('请先选择一个选项');
        return;
    }
    if (currentIndex < QUESTIONS.length - 1) {
        currentIndex++;
        renderQuestion();
    } else {
        submitQuiz();
    }
}

function submitQuiz() {
    const unanswered = answers.findIndex(a => a === null);
    if (unanswered !== -1) {
        currentIndex = unanswered;
        renderQuestion();
        alert('还有题目未作答，请完成后再提交');
        return;
    }

    const level = document.getElementById('targetLevel').value;
    const payload = QUESTIONS.map((q, i) => ({ word: q.word, selected: q.options[answers[i]] }));
    const btn = document.getElementById('nextBtn');
    btn.disabled = true;
    btn.innerText = '提交中...';

    authFetch(`${BASE_URL}/api/word/submit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ level, mode: QUIZ_CONFIG.mode, answers: payload })
    })
        .then(res => res.json())
        .then(data => {
            if (data.code === 0) renderResult(data.data);
            else alert('提交失败：' + data.message);
        })
        .catch(() => alert('网络错误，请检查后端服务是否启动'))
        .finally(() => {
            btn.disabled = false;
            btn.innerText = '提交本组练习';
        });
}

function renderResult(data) {
    document.getElementById('formCard').style.display = 'none';
    document.getElementById('resultCard').style.display = 'block';
    document.getElementById('scoreTag').innerText = `答对 ${data.correct} / ${data.total} 题`;
    document.getElementById('correctNum').innerText = data.correct;
    document.getElementById('masteredNum').innerText = data.mastered_count;

    const wrong = data.wrong_words || [];
    const wrongTitle = document.getElementById('wrongTitle');
    const wrongList = document.getElementById('wrongList');
    if (wrong.length === 0) {
        wrongTitle.style.display = 'none';
        wrongList.innerHTML = `<div class="empty" style="padding:16px 0;">${escapeHtml(QUIZ_CONFIG.allRightText || '全部答对！')}</div>`;
    } else {
        wrongTitle.style.display = 'block';
        wrongList.innerHTML = wrong.map(w => {
            const q = QUESTIONS.find(x => x.word === w.word);
            const meaning = q ? q.question : '';
            return `<div class="wrong-item"><div class="w">${escapeHtml(w.word)}</div><div class="m">${escapeHtml(meaning)}</div></div>`;
        }).join('');
    }
}