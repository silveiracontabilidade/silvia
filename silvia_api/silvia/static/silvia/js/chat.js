function getCookie(name) {
  const value = `; ${document.cookie}`;
  const parts = value.split(`; ${name}=`);
  if (parts.length === 2) return decodeURIComponent(parts.pop().split(';').shift());
  return null;
}

const $form = document.getElementById('chat-form');
const $input = document.getElementById('question');
const $messages = document.getElementById('messages');
const $sources = document.getElementById('sources');

function appendMessage(role, text){
  const div = document.createElement('div');
  div.className = `msg msg--${role}`;
  div.innerHTML = `
    <div class="avatar"></div>
    <div class="bubble"><pre>${text.replace(/[&<>]/g, s=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[s]))}</pre></div>
  `;
  $messages.appendChild(div);
  $messages.scrollTop = $messages.scrollHeight;
}

async function askSilvia(question) {
    const csrftoken = getCookie('csrftoken') || '';
    const filesInput = document.getElementById('files'); // precisa existir no HTML
    const hasFiles = filesInput && filesInput.files.length > 0;

    let res;
    if (hasFiles) {
      // Envio multipart/form-data
      const formData = new FormData();
      formData.append("question", question);
      for (let file of filesInput.files) {
        formData.append("files", file);
      }
      res = await fetch('/api/ask/', {
        method: 'POST',
        headers: { "X-CSRFToken": csrftoken },
        body: formData
      });
    } else {
      // Envio JSON normal
      res = await fetch('/api/ask/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrftoken
        },
        body: JSON.stringify({ question })
      });
    }

    if (!res.ok) {
      const err = await res.json().catch(() => ({ error: `HTTP ${res.status}` }));
      throw new Error(err.error || `Erro ${res.status}`);
    }
    return res.json();
  }


$form.addEventListener('submit', async (e)=>{
  e.preventDefault();
  const q = ($input.value || '').trim();
  if (!q) return;

  appendMessage('user', q);
  $input.value = '';
  appendMessage('bot', 'Pensando…');

  try {
    const data = await askSilvia(q);
    $messages.lastElementChild.querySelector('.bubble pre').textContent = data.answer || '(sem resposta)';
    if (Array.isArray(data.sources) && data.sources.length) {
      const fontes = data.sources.map(
        (s, idx) => `[${idx+1}] ${s.source || s.title || 'Fonte'}`
      ).join('  ');
      const bubble = $messages.lastElementChild.querySelector('.bubble pre');
      bubble.textContent += `\n\nFontes: ${fontes}`;
    }
  } catch (err) {
    $messages.lastElementChild.querySelector('.bubble pre').textContent = `Erro: ${err.message}`;
  }
});
