/**
 * VoteDin — Client-side interactive helpers
 * Handles:
 *  - Mobile sidebar toggle
 *  - Double-submit prevention
 *  - Secure Recent Accounts (username-only localStorage; NEVER stores passwords)
 *  - Ballot selection & confirmation modal
 *  - Lightweight 30-second live polling with visibility pause and error backoff
 */
document.addEventListener('DOMContentLoaded', () => {
  // Mobile sidebar toggle
  const toggleBtn = document.getElementById('vdSidebarToggle');
  const sidebar = document.getElementById('vdSidebar');
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener('click', () => {
      sidebar.classList.toggle('open');
    });
  }

  // Prevent accidental double-submission on forms marked with data-single-submit
  document.querySelectorAll('form[data-single-submit="true"]').forEach((form) => {
    form.addEventListener('submit', () => {
      const btn = form.querySelector('button[type="submit"]');
      if (btn && !btn.disabled) {
        btn.disabled = true;
        btn.dataset.originalHtml = btn.innerHTML;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Processing...';
      }
    });
  });

  // =========================================================================
  // Recent Accounts (Username/Email only; NEVER stores passwords or hashes)
  // =========================================================================
  const RECENT_KEY = 'votedin_recent_accounts_v1';
  const loginForm = document.getElementById('vdLoginForm');
  const recentBox = document.getElementById('vdRecentAccountsBox');
  const recentList = document.getElementById('vdRecentAccountsList');
  const clearBtn = document.getElementById('vdClearRecentAccounts');

  function loadRecentAccounts() {
    try {
      const raw = localStorage.getItem(RECENT_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed.filter((x) => x && typeof x.identifier === 'string') : [];
    } catch {
      return [];
    }
  }

  function saveRecentAccounts(items) {
    try {
      localStorage.setItem(RECENT_KEY, JSON.stringify(items.slice(0, 6)));
    } catch {
      // Ignore storage quota / private-mode errors
    }
  }

  function renderRecentAccounts() {
    if (!recentBox || !recentList) return;
    const items = loadRecentAccounts();
    recentList.innerHTML = '';
    if (!items.length) {
      recentBox.classList.add('d-none');
      return;
    }
    recentBox.classList.remove('d-none');

    const usernameInput = loginForm?.querySelector('input[name="username"]');
    const passwordInput = loginForm?.querySelector('input[name="password"]');
    const tapEnabled = recentBox.dataset.tapEnabled === '1';
    const tapSavedForm = document.getElementById('vdTapSavedForm');
    const tapSavedInput = document.getElementById('vdTapSavedIdentifier');

    items.forEach((item) => {
      const chip = document.createElement('div');
      chip.className = 'btn-group btn-group-sm';

      const selectBtn = document.createElement('button');
      selectBtn.type = 'button';
      selectBtn.className = 'btn btn-vd-outline py-1 px-2';
      selectBtn.style.fontSize = '12px';
      selectBtn.textContent = tapEnabled ? `⚡ ${item.identifier}` : item.identifier;
      selectBtn.title = tapEnabled
        ? 'Tap to sign in immediately (Demo Mode)'
        : 'Click to fill username and enter password';
      selectBtn.addEventListener('click', () => {
        if (tapEnabled && tapSavedForm && tapSavedInput) {
          tapSavedInput.value = item.identifier;
          tapSavedForm.submit();
          return;
        }
        if (usernameInput) {
          usernameInput.value = item.identifier;
          usernameInput.dispatchEvent(new Event('change', { bubbles: true }));
        }
        if (passwordInput) {
          passwordInput.value = '';
          passwordInput.focus();
        }
      });

      const removeBtn = document.createElement('button');
      removeBtn.type = 'button';
      removeBtn.className = 'btn btn-vd-outline py-1 px-2';
      removeBtn.style.fontSize = '12px';
      removeBtn.setAttribute('aria-label', `Remove ${item.identifier}`);
      removeBtn.innerHTML = '&times;';
      removeBtn.addEventListener('click', () => {
        const updated = loadRecentAccounts().filter((x) => x.identifier !== item.identifier);
        saveRecentAccounts(updated);
        renderRecentAccounts();
      });

      chip.appendChild(selectBtn);
      chip.appendChild(removeBtn);
      recentList.appendChild(chip);
    });
  }

  if (loginForm) {
    renderRecentAccounts();
    loginForm.addEventListener('submit', () => {
      const usernameInput = loginForm.querySelector('input[name="username"]');
      const ident = (usernameInput?.value || '').trim();
      if (ident) {
        const existing = loadRecentAccounts().filter((x) => x.identifier.toLowerCase() !== ident.toLowerCase());
        existing.unshift({ identifier: ident, lastUsedAt: new Date().toISOString() });
        saveRecentAccounts(existing);
      }
    });
    clearBtn?.addEventListener('click', () => {
      try {
        localStorage.removeItem(RECENT_KEY);
      } catch {
        // ignore
      }
      renderRecentAccounts();
    });
  }

  // =========================================================================
  // Single & Multiple choice visual selection highlighting
  // =========================================================================
  document.querySelectorAll('.vd-ballot-input').forEach((input) => {
    input.addEventListener('change', () => {
      const form = input.closest('form');
      if (!form) return;

      if (input.type === 'radio') {
        form.querySelectorAll('.vd-ballot-option').forEach((card) => card.classList.remove('selected'));
        if (input.checked) {
          input.closest('.vd-ballot-option')?.classList.add('selected');
        }
      } else if (input.type === 'checkbox') {
        const maxChoices = parseInt(form.dataset.maxChoices || '1', 10);
        const checked = form.querySelectorAll('input.vd-ballot-input:checked');
        if (checked.length > maxChoices) {
          input.checked = false;
          alert(`You may select at most ${maxChoices} candidate(s).`);
          return;
        }
        input.closest('.vd-ballot-option')?.classList.toggle('selected', input.checked);
      }
    });
  });

  // Ballot Review & Confirmation Modal
  const reviewBtn = document.getElementById('vdReviewVoteBtn');
  const confirmModalEl = document.getElementById('vdConfirmVoteModal');
  const summaryList = document.getElementById('vdVoteSummaryList');
  const ballotForm = document.getElementById('vdBallotForm');
  const finalSubmitBtn = document.getElementById('vdFinalSubmitVoteBtn');

  if (reviewBtn && confirmModalEl && summaryList && ballotForm) {
    const modal = new bootstrap.Modal(confirmModalEl);
    reviewBtn.addEventListener('click', () => {
      const method = ballotForm.dataset.votingMethod;
      summaryList.innerHTML = '';
      const selectedItems = [];

      if (method === 'SINGLE_CHOICE' || method === 'MULTIPLE_CHOICE') {
        ballotForm.querySelectorAll('input.vd-ballot-input:checked').forEach((inp) => {
          selectedItems.push({
            label: inp.dataset.candidateName,
            symbol: inp.dataset.candidateSymbol,
          });
        });
      } else if (method === 'RANKED_CHOICE') {
        const ranked = [];
        ballotForm.querySelectorAll('select.vd-rank-select').forEach((sel) => {
          if (sel.value) {
            ranked.push({
              rank: parseInt(sel.value, 10),
              label: sel.dataset.candidateName,
              symbol: sel.dataset.candidateSymbol,
            });
          }
        });
        ranked.sort((a, b) => a.rank - b.rank);
        const ranks = ranked.map((r) => r.rank);
        const uniqueRanks = new Set(ranks);
        if (ranks.length === 0) {
          alert('Please rank at least one candidate before proceeding.');
          return;
        }
        if (uniqueRanks.size !== ranks.length) {
          alert('Each ranked candidate must have a unique preference rank.');
          return;
        }
        for (let i = 1; i <= ranks.length; i++) {
          if (!uniqueRanks.has(i)) {
            alert('Preference ranks must be consecutive starting from 1 (e.g., 1, 2, 3).');
            return;
          }
        }
        ranked.forEach((r) => {
          selectedItems.push({
            label: `#${r.rank} — ${r.label}`,
            symbol: r.symbol,
          });
        });
      }

      if (selectedItems.length === 0) {
        alert('Please select at least one candidate before reviewing your ballot.');
        return;
      }

      selectedItems.forEach((item) => {
        const li = document.createElement('li');
        li.className = 'list-group-item d-flex justify-content-between align-items-center bg-transparent text-reset border-secondary-subtle';
        li.innerHTML = `<strong>${escapeHtml(item.label)}</strong><span class="vd-badge badge-status-upcoming">${escapeHtml(item.symbol)}</span>`;
        summaryList.appendChild(li);
      });

      modal.show();
    });

    if (finalSubmitBtn) {
      finalSubmitBtn.addEventListener('click', () => {
        finalSubmitBtn.disabled = true;
        finalSubmitBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Submitting...';
        ballotForm.submit();
      });
    }
  }

  // =========================================================================
  // Lightweight Live Polling (30s interval, visibility-aware, error backoff)
  // =========================================================================
  const metricNodes = document.querySelectorAll('[data-live-metric]');
  const unreadBadge = document.getElementById('vdUnreadBadge');
  if (metricNodes.length > 0 || unreadBadge) {
    let pollIntervalMs = 30000;
    let pollTimer = null;

    async function pollSummary() {
      if (document.hidden) {
        pollTimer = setTimeout(pollSummary, pollIntervalMs);
        return;
      }
      try {
        const resp = await fetch('/live/summary/', {
          headers: { 'X-Requested-With': 'XMLHttpRequest' },
          credentials: 'same-origin',
        });
        if (resp.status === 401) {
          window.location.href = '/accounts/login/';
          return;
        }
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();

        metricNodes.forEach((el) => {
          const key = el.getAttribute('data-live-metric');
          if (key && Object.prototype.hasOwnProperty.call(data, key) && data[key] !== undefined) {
            el.textContent = String(data[key]);
          }
        });
        if (unreadBadge && typeof data.unread_notifications === 'number') {
          if (data.unread_notifications > 0) {
            unreadBadge.textContent = String(data.unread_notifications);
            unreadBadge.classList.remove('d-none');
          } else {
            unreadBadge.classList.add('d-none');
          }
        }
        pollIntervalMs = 30000;
      } catch {
        // Exponential backoff up to 2 minutes on transient LAN disconnects
        pollIntervalMs = Math.min(pollIntervalMs * 2, 120000);
      }
      pollTimer = setTimeout(pollSummary, pollIntervalMs);
    }

    pollTimer = setTimeout(pollSummary, pollIntervalMs);
  }

  // =========================================================================
  // Live Countdown Timers (data-countdown-to="<ISO8601>")
  // =========================================================================
  const countdownNodes = document.querySelectorAll('[data-countdown-to]');
  if (countdownNodes.length > 0) {
    const uiLang = document.documentElement.getAttribute('lang') || 'en';
    function formatRemaining(ms) {
      if (ms <= 0) return null;
      const totalSec = Math.floor(ms / 1000);
      const days = Math.floor(totalSec / 86400);
      const hrs = Math.floor((totalSec % 86400) / 3600);
      const mins = Math.floor((totalSec % 3600) / 60);
      const secs = totalSec % 60;
      const pad = (n) => String(n).padStart(2, '0');
      if (days > 0) return `${days}d ${pad(hrs)}h ${pad(mins)}m ${pad(secs)}s`;
      return `${pad(hrs)}h ${pad(mins)}m ${pad(secs)}s`;
    }

    function updateCountdowns() {
      const now = Date.now();
      countdownNodes.forEach((el) => {
        const targetStr = el.getAttribute('data-countdown-to');
        const targetMs = Date.parse(targetStr);
        if (Number.isNaN(targetMs)) return;
        const diff = targetMs - now;
        const formatted = formatRemaining(diff);
        if (formatted === null) {
          const endedEn = el.getAttribute('data-ended-en') || 'Closed';
          const endedBn = el.getAttribute('data-ended-bn') || 'সমাপ্ত';
          el.textContent = uiLang === 'bn' ? endedBn : endedEn;
        } else {
          const prefixEn = el.getAttribute('data-prefix-en') || '';
          const prefixBn = el.getAttribute('data-prefix-bn') || '';
          const prefix = uiLang === 'bn' ? prefixBn : prefixEn;
          el.textContent = prefix ? `${prefix} ${formatted}` : formatted;
        }
      });
    }

    updateCountdowns();
    setInterval(updateCountdowns, 1000);
  }
});

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text || '';
  return div.innerHTML;
}
