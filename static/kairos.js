/* KAIROS — Shared JavaScript Utilities */

// ── Toast Notifications ──
function showToast(message, type = 'info') {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const toast = document.createElement('div');
  toast.className = 'toast ' + type;
  toast.textContent = message;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(100%)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 4000);
}

// ── Mobile Menu ──
function toggleMobileMenu() {
  const menu = document.getElementById('mobileMenu');
  if (menu) menu.classList.toggle('open');
}

// Close mobile menu on outside click
document.addEventListener('click', (e) => {
  const menu = document.getElementById('mobileMenu');
  const btn = document.querySelector('.mobile-menu-btn');
  if (menu && btn && !menu.contains(e.target) && !btn.contains(e.target)) {
    menu.classList.remove('open');
  }
});

// ── Auth Headers Helper ──
function authHeaders() {
  const token = localStorage.getItem('kairos_token');
  return token ? { 'Authorization': 'Bearer ' + token } : {};
}

// ── Token Validation on Load ──
(function initAuth() {
  const token = localStorage.getItem('kairos_token');
  const path = window.location.pathname;

  // On logout page: wipe everything immediately, then redirect home
  if (path === '/logout-client') {
    localStorage.removeItem('kairos_token');
    document.cookie = 'kairos_token=; Max-Age=0; path=/; SameSite=Lax';
    window.location.replace('/');
    return;
  }

  // On auth pages: if no token, nothing to do
  if (!token) return;

  // On login/signup: token still exists from a previous session.
  // Do NOT re-sync the cookie here — the server already cleared it on logout.
  // Just silently validate; if valid the server-side redirect already handled it.
  if (path === '/login' || path === '/signup') {
    // Clear stale localStorage token if cookie is already gone
    // (means server logged us out) — prevents the re-sync loop
    if (!document.cookie.includes('kairos_token')) {
      localStorage.removeItem('kairos_token');
    }
    return;
  }

  // All other pages: validate token and keep cookie in sync
  fetch('/api/auth/me', { headers: authHeaders() })
    .then(r => {
      if (!r.ok) {
        // Token expired or invalid — clear both
        localStorage.removeItem('kairos_token');
        document.cookie = 'kairos_token=; Max-Age=0; path=/; SameSite=Lax';
        const protectedPaths = ['/dashboard', '/stats', '/roadmaps', '/chat', '/profile', '/onboarding', '/city'];
        if (protectedPaths.some(p => path.startsWith(p))) {
          window.location.href = '/login';
        }
      } else if (!document.cookie.includes('kairos_token')) {
        // Token valid but cookie missing (e.g. cookie expired before localStorage)
        // Re-sync only on non-auth pages
        document.cookie = 'kairos_token=' + token + '; Max-Age=' + (7 * 24 * 3600) + '; path=/; SameSite=Lax';
      }
    })
    .catch(() => { /* network error — fail silently */ });
})();

// ── Smooth Scroll ──
document.querySelectorAll('a[href^="#"]').forEach(anchor => {
  anchor.addEventListener('click', function(e) {
    const target = document.querySelector(this.getAttribute('href'));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth' });
    }
  });
});

// ── Form Validation Helpers ──
function validateEmail(email) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
}

function validatePassword(password) {
  return password.length >= 6;
}

function validateName(name) {
  return name.length >= 2 && /^[\w\s\-]+$/.test(name);
}

// ── Debounce ──
function debounce(fn, ms) {
  let timer;
  return function(...args) {
    clearTimeout(timer);
    timer = setTimeout(() => fn.apply(this, args), ms);
  };
}

// ── Intersection Observer for animations ──
const observerOptions = { threshold: 0.1, rootMargin: '0px 0px -50px 0px' };
const fadeObserver = new IntersectionObserver((entries) => {
  entries.forEach(entry => {
    if (entry.isIntersecting) {
      entry.target.style.opacity = '1';
      entry.target.style.transform = 'translateY(0)';
    }
  });
}, observerOptions);

document.querySelectorAll('.feature-card, .stat-card, .achievement-card').forEach(el => {
  el.style.opacity = '0';
  el.style.transform = 'translateY(20px)';
  el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
  fadeObserver.observe(el);
});

console.log('✦ KAIROS loaded');


// ── Burnout Assessment Modal ──
function checkBurnoutAssessment() {
  fetch('/api/auth/me', { headers: authHeaders() })
    .then(res => {
      if (!res.ok) return;
      return res.json();
    })
    .then(data => {
      if (data && data.needs_burnout_check) {
        showBurnoutModal();
      }
    })
    .catch(err => console.error('Burnout check error:', err));
}

function selectTime(btn) {
  document.querySelectorAll('.time-chip').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  document.getElementById('burnoutTime').value = btn.getAttribute('data-val');
}

function showBurnoutModal() {
  const overlay = document.getElementById('burnoutOverlay');
  if (!overlay) return;
  overlay.style.display = 'flex';

  // Reset to form view
  const form = document.getElementById('burnoutForm');
  const result = document.getElementById('burnoutResult');
  if (form) form.style.display = 'block';
  if (result) result.style.display = 'none';

  // Wire up sliders
  [['burnoutEnergy','energyValue'],['burnoutMotivation','motivationValue'],
   ['burnoutStress','stressValue'],['burnoutSleep','sleepValue']].forEach(([id, dispId]) => {
    const slider = document.getElementById(id);
    const disp   = document.getElementById(dispId);
    if (slider && disp) {
      disp.textContent = slider.value;
      slider.oninput = () => { disp.textContent = slider.value; };
    }
  });
}

async function submitBurnoutAssessment() {
  const data = {
    energy:     parseInt(document.getElementById('burnoutEnergy').value),
    motivation: parseInt(document.getElementById('burnoutMotivation').value),
    stress:     parseInt(document.getElementById('burnoutStress').value),
    sleep:      parseInt(document.getElementById('burnoutSleep').value)
  };

  const studyTime = parseFloat(document.getElementById('burnoutTime').value) || 1;

  try {
    // Submit burnout assessment
    const res = await fetch('/api/assessment/burnout', {
      method: 'POST',
      headers: { ...authHeaders(), 'Content-Type': 'application/json' },
      body: JSON.stringify(data)
    });
    const result = await res.json();

    // Also update study time if changed
    await fetch('/api/auth/me', {
      method: 'PATCH',
      headers: { ...authHeaders(), 'Content-Type': 'application/json' },
      body: JSON.stringify({ study_time: studyTime, energy_level: data.energy })
    });

    if (result.success) {
      const form = document.getElementById('burnoutForm');
      const resultDiv = document.getElementById('burnoutResult');
      if (form) form.style.display = 'none';
      if (resultDiv) resultDiv.style.display = 'block';

      const emoji = result.burnout_level === 'high' ? '😰' : result.burnout_level === 'medium' ? '😐' : '😊';
      const icon = document.getElementById('burnoutResultIcon');
      const title = document.getElementById('burnoutResultTitle');
      const text = document.getElementById('burnoutResultText');
      if (icon) icon.textContent = emoji;
      if (title) title.textContent = result.burnout_level === 'high'
        ? 'Take it easy today 💙'
        : result.burnout_level === 'medium'
        ? 'Balanced day ahead 👍'
        : 'You\'re on fire today! 🔥';
      if (text) text.textContent = result.recommendation;

      showToast('Daily check-in saved! 🌟', 'success');
    } else {
      showToast('Could not save check-in', 'error');
    }
  } catch (err) {
    console.error('Burnout assessment error:', err);
    showToast('Error saving check-in', 'error');
  }
}

function closeBurnoutModal() {
  const overlay = document.getElementById('burnoutOverlay');
  if (overlay) overlay.style.display = 'none';
}

// Check burnout on page load (only on authenticated pages)
document.addEventListener('DOMContentLoaded', () => {
  const isAuth = document.body.getAttribute('data-authenticated') === 'true';
  const path = window.location.pathname;
  // Only on dashboard and main app pages, not on auth/landing pages
  const skipPages = ['/', '/login', '/signup', '/onboarding', '/logout'];
  if (!isAuth || skipPages.includes(path)) return;

  // Wait for page to fully settle, then check
  setTimeout(checkBurnoutAssessment, 800);
});
