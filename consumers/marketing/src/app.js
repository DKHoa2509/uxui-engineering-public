'use strict';
const root = document.documentElement;
const theme = document.getElementById('theme');
theme.addEventListener('change', () => { root.dataset.theme = theme.value; });
const form = document.getElementById('booking');
const input = document.getElementById('name');
const error = document.getElementById('name-error');
const status = document.getElementById('booking-status');
let attempts = 0;
form.addEventListener('submit', event => {
  event.preventDefault();
  const ok = !!input.value.trim();
  input.setAttribute('aria-invalid', String(!ok));
  error.hidden = ok;
  status.textContent = ok ? `Lần kiểm tra ${++attempts}: hợp lệ. Chưa gửi dữ liệu.` : 'Cần nhập tên mẫu.';
  if (!ok) input.focus();
});
