(function () {
  'use strict';

  const chat = document.getElementById('chat');
  const input = document.getElementById('input');
  const sendBtn = document.getElementById('send');
  const statusDot = document.getElementById('status-dot');
  const statusText = document.getElementById('status-text');
  const suggestions = document.getElementById('suggestions');
  const clearBtn = document.getElementById('btn-clear');

  const STORE_KEY = 'ocui-history-v1';
  let busy = false;
  let history = [];

  // ---------- tiny markdown renderer (safe: escapes HTML first) ----------
  function escapeHtml(s) {
    return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function renderMarkdown(text) {
    let out = escapeHtml(String(text));

    // code blocks first
    const blocks = [];
    out = out.replace(/```([\s\S]*?)```/g, (m, code) => {
      blocks.push('<pre><code>' + code.trim() + '</code></pre>');
      return '\u0000BLOCK\u0000';
    });

    // inline code
    out = out.replace(/`([^`]+)`/g, '<code>$1</code>');

    // headings
    out = out.replace(/^#{1,3}\s+(.+)$/gm, '<h3>$1</h3>');

    // bold & italic
    out = out.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    out = out.replace(/\*([^*]+)\*/g, '<em>$1</em>');

    // links
    out = out.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');

    // lists
    out = out.replace(/(?:^|\n)((?:[-*]\s+.+(?:\n|$))+)/g, (m, list) => {
      const items = list.split('\n').filter(Boolean).map((l) => l.replace(/^[-*]\s+/, ''));
      return '\n<ul><li>' + items.join('</li><li>') + '</li></ul>\n';
    });
    out = out.replace(/(?:^|\n)((?:\d+[.)]\s+.+(?:\n|$))+)/g, (m, list) => {
      const items = list.split('\n').filter(Boolean).map((l) => l.replace(/^\d+[.)]\s+/, ''));
      return '\n<ol><li>' + items.join('</li><li>') + '</li></ol>\n';
    });

    // paragraphs
    out = out.replace(/\n{2,}/g, '</p><p>');

    // restore blocks
    out = out.replace(/\u0000BLOCK\u0000/g, () => blocks.shift() || '');

    // single line breaks
    out = out.replace(/([^\n])\n(?!\n)/g, '$1<br>');

    return '<p>' + out + '</p>';
  }

  // ---------- dom helpers ----------
  function addMessage(role, html, time) {
    const wrap = document.createElement('div');
    wrap.className = 'msg ' + role;

    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    bubble.innerHTML = html;
    wrap.appendChild(bubble);

    const t = document.createElement('div');
    t.className = 'time';
    t.textContent = time || new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    wrap.appendChild(t);

    chat.appendChild(wrap);
    scrollBottom();
    return wrap;
  }

  function addTyping() {
    const wrap = document.createElement('div');
    wrap.className = 'msg bot';
    wrap.id = 'typing';
    const bubble = document.createElement('div');
    bubble.className = 'bubble';
    bubble.innerHTML = '<div class="typing"><span></span><span></span><span></span></div>';
    wrap.appendChild(bubble);
    chat.appendChild(wrap);
    scrollBottom();
  }

  function removeTyping() {
    const el = document.getElementById('typing');
    if (el) el.remove();
  }

  function scrollBottom() {
    chat.scrollTop = chat.scrollHeight;
  }

  function setStatus(state) {
    statusDot.className = 'dot ' + state;
    statusText.textContent =
      state === 'on' ? 'online · connected to gateway' :
      state === 'off' ? 'offline' : 'connecting…';
  }

  function saveHistory() {
    try { localStorage.setItem(STORE_KEY, JSON.stringify(history)); } catch (e) { /* ignore */ }
  }

  function loadHistory() {
    try {
      const raw = localStorage.getItem(STORE_KEY);
      if (!raw) return;
      const items = JSON.parse(raw);
      if (!Array.isArray(items)) return;
      history = items;
      items.forEach(({ role, html, time }) => addMessage(role, html, time));
    } catch (e) { /* ignore */ }
  }

  // ---------- welcome ----------
  function showWelcome() {
    if (history.length === 0 && !document.querySelector('.welcome')) {
      const w = document.createElement('div');
      w.className = 'welcome';
      w.innerHTML =
        '<div class="big">🦞</div>' +
        '<h2>Hey, I\'m your assistant</h2>' +
        '<p>Ask me anything — check your PC, search the web, set reminders, ' +
        'create images, automate stuff. Everything runs locally on your machine.</p>';
      chat.appendChild(w);
    }
  }

  // ---------- send ----------
  async function send(text) {
    const message = (text != null ? String(text) : input.value).trim();
    if (!message || busy) return;

    const time = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    const html = '<p>' + escapeHtml(message).replace(/\n/g, '<br>') + '</p>';
    addMessage('user', html, time);
    history.push({ role: 'user', html, time });
    saveHistory();

    input.value = '';
    autoResize();
    hideSuggestions();
    setBusy(true);
    addTyping();

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message }),
      });
      const data = await res.json().catch(() => ({}));
      removeTyping();

      if (!res.ok || data.error) {
        const errHtml = '<p>⚠️ ' + escapeHtml(data.error || 'Something went wrong') + '</p>';
        const wrap = addMessage('bot', errHtml, time);
        const retry = document.createElement('button');
        retry.className = 'retry';
        retry.textContent = '↻ Retry';
        retry.onclick = () => send(message);
        wrap.querySelector('.time').before(retry);
        history.push({ role: 'bot', html: errHtml, time });
      } else {
        const replyHtml = renderMarkdown(data.reply || '_(empty reply)_');
        const wrap = addMessage('bot', replyHtml, time);
        wrap.querySelector('.bubble').classList.add('rich');
        history.push({ role: 'bot', html: replyHtml, time });
      }
      saveHistory();
    } catch (e) {
      removeTyping();
      const errHtml = '<p>⚠️ ' + escapeHtml(String(e.message || e)) + '</p>';
      addMessage('bot', errHtml, time);
      history.push({ role: 'bot', html: errHtml, time });
      saveHistory();
    } finally {
      setBusy(false);
      showSuggestionsIfEmpty();
    }
  }

  function setBusy(b) {
    busy = b;
    sendBtn.disabled = b;
    input.disabled = b;
    if (!b) input.focus();
  }

  // ---------- suggestions ----------
  function hideSuggestions() { suggestions.style.display = 'none'; }
  function showSuggestionsIfEmpty() {
    const hasMessages = document.querySelectorAll('.msg').length > 0;
    suggestions.style.display = hasMessages ? 'none' : 'flex';
  }

  suggestions.addEventListener('click', (e) => {
    const chip = e.target.closest('.chip');
    if (chip) send(chip.dataset.q);
  });

  // ---------- input ----------
  function autoResize() {
    input.style.height = 'auto';
    input.style.height = Math.min(input.scrollHeight, 150) + 'px';
  }

  input.addEventListener('input', autoResize);
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  });

  sendBtn.addEventListener('click', () => send());

  // ---------- clear ----------
  clearBtn.addEventListener('click', () => {
    chat.innerHTML = '';
    history = [];
    saveHistory();
    showWelcome();
    showSuggestionsIfEmpty();
    input.focus();
  });

  // ---------- health ----------
  async function checkHealth() {
    try {
      const res = await fetch('/api/health');
      if (res.ok) setStatus('on');
      else setStatus('off');
    } catch (e) {
      setStatus('off');
    }
  }

  // ---------- init ----------
  loadHistory();
  showWelcome();
  showSuggestionsIfEmpty();
  checkHealth();
  setInterval(checkHealth, 30000);
  input.focus();
})();