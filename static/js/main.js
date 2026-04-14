/* ============================================================
   KAIRO v3 — main.js
   ============================================================ */
'use strict';

// ── Theme — apply BEFORE paint to avoid flash ─────────────────
(function applyThemeEarly() {
  const saved = localStorage.getItem('kairo-theme') || 'light';
  document.documentElement.setAttribute('data-theme', saved);
})();

// ── Theme toggle ──────────────────────────────────────────────
(function initTheme() {
  const btn   = document.getElementById('themeToggle');
  const label = document.getElementById('themeLabel');

  function getTheme() { return document.documentElement.getAttribute('data-theme') || 'light'; }

  function updateUI(theme) {
    if (label) label.textContent = theme === 'dark' ? 'Modo claro' : 'Modo escuro';
  }

  updateUI(getTheme());

  btn && btn.addEventListener('click', () => {
    const next = getTheme() === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', next);
    localStorage.setItem('kairo-theme', next);
    updateUI(next);
  });
})();

// ── Mobile sidebar ────────────────────────────────────────────
(function initMobileSidebar() {
  const sidebar  = document.getElementById('sidebar');
  const overlay  = document.getElementById('sidebarOverlay');
  const menuBtn  = document.getElementById('mobileMenuBtn');

  function open()  {
    sidebar?.classList.add('is-open');
    if (overlay) overlay.style.display = 'block';
    document.body.style.overflow = 'hidden';
  }

  function close() {
    sidebar?.classList.remove('is-open');
    if (overlay) overlay.style.display = 'none';
    document.body.style.overflow = '';
  }

  menuBtn?.addEventListener('click', open);
  overlay?.addEventListener('click', close);
})();

// ── Flash auto-dismiss ────────────────────────────────────────
(function initFlash() {
  document.querySelectorAll('.flash').forEach(el => {
    const dismiss = () => {
      el.style.transition = 'opacity 200ms ease, transform 200ms ease';
      el.style.opacity = '0';
      el.style.transform = 'translateX(16px)';
      setTimeout(() => el.remove(), 220);
    };
    el.querySelector('.flash__close')?.addEventListener('click', dismiss);
    setTimeout(dismiss, 5000);
  });
})();

// ── Delete dialog ─────────────────────────────────────────────
(function initDeleteDialog() {
  const overlay  = document.getElementById('deleteDialog');
  if (!overlay) return;

  const cancelBtn   = document.getElementById('dialogCancel');
  const confirmForm = document.getElementById('dialogForm');
  const nameEl      = document.getElementById('dialogName');

  const open = (url, name) => {
    if (nameEl)      nameEl.textContent = name || 'este item';
    if (confirmForm) confirmForm.action = url;
    overlay.classList.add('is-open');
    document.body.style.overflow = 'hidden';
    setTimeout(() => cancelBtn?.focus(), 80);
  };

  const close = () => {
    overlay.classList.remove('is-open');
    document.body.style.overflow = '';
  };

  document.querySelectorAll('[data-delete-url]').forEach(btn => {
    btn.addEventListener('click', e => {
      e.preventDefault();
      e.stopPropagation();
      open(btn.dataset.deleteUrl, btn.dataset.name || btn.dataset.taskTitle);
    });
  });

  cancelBtn?.addEventListener('click', close);
  overlay.addEventListener('click', e => { if (e.target === overlay) close(); });
  document.addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
})();

// ── View toggle ───────────────────────────────────────────────
(function initViewToggle() {
  const btns    = document.querySelectorAll('[data-view]');
  if (!btns.length) return;

  const views = {
    grid:   document.getElementById('viewGrid'),
    list:   document.getElementById('viewList'),
    kanban: document.getElementById('viewKanban'),
  };

  const activate = v => {
    btns.forEach(b => b.classList.toggle('is-active', b.dataset.view === v));
    Object.entries(views).forEach(([key, el]) => {
      if (el) el.style.display = key === v ? '' : 'none';
    });
    localStorage.setItem('kairo-view', v);
  };

  btns.forEach(btn => btn.addEventListener('click', () => activate(btn.dataset.view)));

  // Restore saved view
  activate(localStorage.getItem('kairo-view') || 'grid');
})();

// ── Inline status toggle ──────────────────────────────────────
(function initStatusToggle() {
  document.querySelectorAll('[data-status-toggle]').forEach(btn => {
    btn.addEventListener('click', async e => {
      e.preventDefault();
      e.stopPropagation();

      const id   = btn.dataset.taskId;
      const next = btn.dataset.nextStatus;
      if (!id || !next) return;

      const orig = btn.textContent;
      btn.disabled = true;
      btn.textContent = '…';

      try {
        const res = await fetch(`/tasks/${id}/status`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ status: next }),
        });
        if (!res.ok) throw new Error();
        window.location.reload();
      } catch {
        btn.disabled = false;
        btn.textContent = orig;
      }
    });
  });
})();

// ── Subtask toggle ────────────────────────────────────────────
(function initSubtaskToggle() {
  document.querySelectorAll('[data-subtask-toggle]').forEach(item => {
    item.addEventListener('click', async () => {
      const taskId = item.dataset.taskId;
      const index  = parseInt(item.dataset.index, 10);

      try {
        const res = await fetch(`/tasks/${taskId}/subtask`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ index }),
        });
        if (!res.ok) throw new Error();
        const data = await res.json();

        item.classList.toggle('is-done', data.done);
        const check = item.querySelector('.subtask-item__check');
        if (check) check.textContent = data.done ? '✓' : '';

        if (data.progress) {
          const p   = data.progress;
          const pct = Math.round(p.done / p.total * 100);
          const lbl = document.querySelector('.subtask-checklist__prog');
          if (lbl) lbl.textContent = `${p.done}/${p.total}`;
          const fill = document.querySelector('.progress-bar-wrap__fill[data-subtask]');
          if (fill) fill.style.width = pct + '%';
        }
      } catch { /* silent */ }
    });
  });
})();

// ── Kanban drag & drop ────────────────────────────────────────
(function initKanban() {
  const board = document.getElementById('viewKanban');
  if (!board) return;

  let dragging = null;

  board.querySelectorAll('.task-card[data-task-id]').forEach(card => {
    card.setAttribute('draggable', 'true');

    card.addEventListener('dragstart', () => {
      dragging = card;
      setTimeout(() => card.classList.add('dragging'), 0);
    });

    card.addEventListener('dragend', () => {
      card.classList.remove('dragging');
      dragging = null;
      board.querySelectorAll('.kanban-col__body').forEach(c => c.classList.remove('drag-over'));
    });
  });

  board.querySelectorAll('.kanban-col__body').forEach(col => {
    col.addEventListener('dragover', e => {
      e.preventDefault();
      board.querySelectorAll('.kanban-col__body').forEach(c => c.classList.remove('drag-over'));
      col.classList.add('drag-over');
    });

    col.addEventListener('dragleave', () => col.classList.remove('drag-over'));

    col.addEventListener('drop', async e => {
      e.preventDefault();
      col.classList.remove('drag-over');
      if (!dragging) return;

      const newStatus = col.closest('.kanban-col')?.dataset.status;
      const taskId    = dragging.dataset.taskId;
      if (!newStatus || !taskId) return;

      col.appendChild(dragging);

      const badge = dragging.querySelector('[class*="badge-status"]');
      if (badge) {
        const cls = `badge badge-status-${newStatus.replace('_', '-')}`;
        badge.className = cls;
        badge.textContent = { todo: 'A fazer', in_progress: 'Em progresso', done: 'Concluída' }[newStatus] || newStatus;
      }

      updateKanbanCounts(board);

      await fetch(`/tasks/${taskId}/status`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ status: newStatus }),
      }).catch(() => {});
    });
  });

  function updateKanbanCounts(board) {
    board.querySelectorAll('.kanban-col').forEach(col => {
      const body  = col.querySelector('.kanban-col__body');
      const empty = col.querySelector('.kanban-col__empty');
      const count = col.querySelector('.kanban-col__count');
      if (!body) return;
      const cards = body.querySelectorAll('.task-card');
      if (empty) empty.style.display = cards.length === 0 ? '' : 'none';
      if (count) count.textContent = cards.length;
    });
  }
})();

// ── Card click navigation ─────────────────────────────────────
(function initCardNav() {
  document.querySelectorAll('.task-card[data-href]').forEach(card => {
    card.addEventListener('click', e => {
      if (e.target.closest('button, a, [data-delete-url], [data-status-toggle]')) return;
      window.location.href = card.dataset.href;
    });
  });

  document.querySelectorAll('.task-list-item[data-href]').forEach(row => {
    row.addEventListener('click', e => {
      if (e.target.closest('button, a')) return;
      window.location.href = row.dataset.href;
    });
  });
})();

// ── Progress bars animate on load ────────────────────────────
(function initProgressBars() {
  document.querySelectorAll(
    '.progress-bar-wrap__fill, .project-card__prog-fill, .subtask-mini-bar__fill'
  ).forEach(el => {
    const target = el.dataset.width ?? el.style.width ?? '0';
    el.style.width = '0%';
    requestAnimationFrame(() =>
      requestAnimationFrame(() => {
        el.style.width = (typeof target === 'string' && target.endsWith('%'))
          ? target
          : target + '%';
      })
    );
  });
})();

// ── Search debounce ───────────────────────────────────────────
(function initSearch() {
  const form  = document.getElementById('filterForm');
  const input = document.getElementById('searchInput');
  if (!form || !input) return;
  let t;
  input.addEventListener('input', () => {
    clearTimeout(t);
    t = setTimeout(() => form.requestSubmit(), 380);
  });
})();

// ── Filter auto-submit ────────────────────────────────────────
(function initFilterSelects() {
  document.querySelectorAll('.filter-select').forEach(sel => {
    sel.addEventListener('change', () => sel.closest('form')?.requestSubmit());
  });
})();

// ── Subtask builder in form ───────────────────────────────────
(function initSubtaskBuilder() {
  const container = document.getElementById('subtaskContainer');
  const addBtn    = document.getElementById('addSubtaskBtn');
  if (!container || !addBtn) return;

  addBtn.addEventListener('click', () => addRow('', false));

  function addRow(text, done) {
    const idx = container.children.length;
    const row = document.createElement('div');
    row.className = 'subtask-row';
    row.innerHTML = `
      <input type="checkbox" name="subtask_done" value="${idx}" ${done ? 'checked' : ''} />
      <input type="text" name="subtask_text" value="${escHtml(text)}" placeholder="Subtarefa…" autocomplete="off" />
      <button type="button" class="subtask-remove" title="Remover">✕</button>
    `;
    row.querySelector('.subtask-remove').addEventListener('click', () => { row.remove(); reindex(); });
    container.appendChild(row);
    row.querySelector('input[type="text"]').focus();
  }

  function reindex() {
    container.querySelectorAll('input[type="checkbox"]').forEach((cb, i) => { cb.value = i; });
  }

  function escHtml(s) { return s.replace(/&/g,'&amp;').replace(/"/g,'&quot;'); }
})();

// ── Char counter ──────────────────────────────────────────────
(function initCharCount() {
  document.querySelectorAll('[data-max]').forEach(input => {
    const max = parseInt(input.dataset.max, 10);
    const el  = document.getElementById(input.dataset.countEl);
    if (!el) return;
    const update = () => {
      el.textContent = `${input.value.length} / ${max}`;
      el.style.color = input.value.length > max - 20 ? 'var(--urg-text)' : 'var(--text-3)';
    };
    input.addEventListener('input', update);
    update();
  });
})();

// ── Form validation ───────────────────────────────────────────
(function initFormValidation() {
  const form = document.getElementById('taskForm');
  if (!form) return;
  form.addEventListener('submit', e => {
    let ok = true;
    form.querySelectorAll('[required]').forEach(f => {
      const err = f.closest('.form-group')?.querySelector('.form-err');
      if (!f.value.trim()) {
        ok = false;
        f.classList.add('has-error');
        err?.classList.add('show');
      } else {
        f.classList.remove('has-error');
        err?.classList.remove('show');
      }
    });
    if (!ok) e.preventDefault();
  });

  form.querySelectorAll('[required]').forEach(f => {
    f.addEventListener('input', () => {
      f.classList.remove('has-error');
      f.closest('.form-group')?.querySelector('.form-err')?.classList.remove('show');
    });
  });
})();

// ── Color swatches ────────────────────────────────────────────
(function initColorSwatches() {
  const hidden = document.getElementById('colorInput');
  if (!hidden) return;
  document.querySelectorAll('.color-swatch').forEach(sw => {
    if (sw.dataset.color === hidden.value) sw.classList.add('selected');
    sw.addEventListener('click', () => {
      document.querySelectorAll('.color-swatch').forEach(s => s.classList.remove('selected'));
      sw.classList.add('selected');
      hidden.value = sw.dataset.color;
    });
  });
})();

// ── Keyboard shortcuts ────────────────────────────────────────
(function initKeyboard() {
  document.addEventListener('keydown', e => {
    if (['INPUT','TEXTAREA','SELECT'].includes(e.target.tagName)) return;
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (e.key === 'n' || e.key === 'N') window.location.href = '/tasks/new';
  });
})();
