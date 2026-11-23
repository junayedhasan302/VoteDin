/**
 * VoteDin — Client-side interactive helpers
 * Handles sidebar toggle, double-submit prevention, ballot review confirmation,
 * and multiple-choice limit enforcement (always re-validated on backend).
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
        const original = btn.innerHTML;
        btn.dataset.originalHtml = original;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Processing...';
      }
    });
  });

  // Single & Multiple choice visual selection highlighting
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
        // Validate unique consecutive ranks client-side before opening modal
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
});

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text || '';
  return div.innerHTML;
}
