const status = document.getElementById('status');
chrome.storage.local.get(['status', 'token']).then(data => {
  status.textContent = data.status || 'Hali ulanmagan';
  document.getElementById('token').value = data.token || '';
});
document.getElementById('save').onclick = async () => {
  const token = document.getElementById('token').value.trim();
  if (!token) {status.textContent = 'Student tokenini kiriting.'; return;}
  await chrome.storage.local.set({token});
  status.textContent = 'Saqlandi. Biror veb-sahifaga o‘ting.';
};
document.getElementById('disconnect').onclick = async () => {
  await chrome.storage.local.remove(['token', 'status']);
  await chrome.action.setBadgeText({text: 'OFF'});
  document.getElementById('token').value = '';
  status.textContent = 'Brauzer ulanishi uzildi.';
};
