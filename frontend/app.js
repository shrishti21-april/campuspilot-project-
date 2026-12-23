const form = document.getElementById('askForm');
const input = document.getElementById('question');
const conversation = document.getElementById('conversation');
const welcome = document.getElementById('welcome');
const methodSelect = document.getElementById('method');
const sendButton = document.getElementById('sendButton');
const toast = document.getElementById('toast');
const serviceStatus = document.getElementById('serviceStatus');
const sourceCount = document.getElementById('sourceCount');
let toastTimer;

function showToast(message) {
  toast.textContent = message;
  toast.classList.add('show');
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove('show'), 3500);
}
function addMessage(role, text, sources = [], confidence = null, grounded = true) {
  const wrap = document.createElement('div');
  wrap.className = `message ${role}`;
  const avatar = document.createElement('div');
  avatar.className = 'message-avatar';
  avatar.textContent = role === 'assistant' ? 'C' : 'YOU';
  const bubble = document.createElement('div');
  bubble.className = 'bubble';
  if (role === 'assistant') {
    const label = document.createElement('div');
    label.className = 'answer-label';
    label.textContent = grounded ? 'Answer from your knowledge base' : 'No reliable source found';
    bubble.appendChild(label);
  }
  const body = document.createElement('div');
  body.textContent = text;
  bubble.appendChild(body);
  if (sources.length) {
    const citations = document.createElement('div');
    citations.className = 'citations';
    sources.forEach(source => {
      const badge = document.createElement('span');
      badge.className = 'citation';
      badge.textContent = `↗ ${source.title || source.file}`;
      badge.title = `${source.file} · ${source.retrieval || 'retrieved source'}`;
      citations.appendChild(badge);
    });
    bubble.appendChild(citations);
  }
  if (confidence !== null && grounded) {
    const meta = document.createElement('div');
    meta.className = 'confidence';
    meta.textContent = `Retrieval: ${methodSelect.value} · relevance ${Number(confidence).toFixed(2)}`;
    bubble.appendChild(meta);
  }
  wrap.append(avatar, bubble);
  conversation.appendChild(wrap);
  wrap.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  return wrap;
}
function addTyping() {
  const wrap = document.createElement('div');
  wrap.className = 'message assistant';
  wrap.innerHTML = '<div class="message-avatar">C</div><div class="bubble"><div class="typing"><i></i><i></i><i></i></div></div>';
  conversation.appendChild(wrap);
  wrap.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  return wrap;
}
async function ask(question) {
  const q = question.trim();
  if (q.length < 3) return;
  welcome.hidden = true;
  addMessage('user', q);
  input.value = '';
  input.style.height = 'auto';
  sendButton.disabled = true;
  const typing = addTyping();
  try {
    const response = await fetch('/v1/query', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ question: q, top_k: 3, method: methodSelect.value })
    });
    const payload = await response.json();
    typing.remove();
    if (!response.ok) throw new Error(payload.detail || 'The request could not be completed.');
    addMessage('assistant', payload.answer, payload.sources || [], payload.confidence, payload.grounded);
  } catch (error) {
    typing.remove();
    addMessage('assistant', 'I could not reach the CampusPilot API. Check that the server is running, then try again.', [], null, false);
    showToast(error.message || 'Connection failed');
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
}
form.addEventListener('submit', event => { event.preventDefault(); ask(input.value); });
input.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey) { event.preventDefault(); form.requestSubmit(); }
});
input.addEventListener('input', () => { input.style.height = 'auto'; input.style.height = `${Math.min(input.scrollHeight, 150)}px`; });
document.querySelectorAll('.suggestion').forEach(button => button.addEventListener('click', () => ask(button.dataset.prompt)));
document.getElementById('newChat').addEventListener('click', () => {
  conversation.replaceChildren(); welcome.hidden = false; input.value = ''; input.focus();
  document.getElementById('sidebar').classList.remove('open');
});
document.getElementById('mobileMenu').addEventListener('click', () => document.getElementById('sidebar').classList.toggle('open'));
document.addEventListener('click', event => {
  const sidebar = document.getElementById('sidebar');
  if (window.innerWidth <= 780 && sidebar.classList.contains('open') && !sidebar.contains(event.target) && !event.target.closest('#mobileMenu')) sidebar.classList.remove('open');
});
fetch('/health').then(response => response.json()).then(data => {
  serviceStatus.textContent = 'API connected';
  document.querySelector('.status-orb').classList.add('ok');
  fetch('/v1/sources').then(r => r.json()).then(sources => { sourceCount.textContent = `${sources.count} knowledge sources indexed`; });
}).catch(() => { serviceStatus.textContent = 'API unavailable'; sourceCount.textContent = 'Start the local server'; });
