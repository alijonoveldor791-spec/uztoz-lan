// Sends only the focused browser's active public page. No page contents or history API.
let running = false;
async function report() {
  if (running) return;
  running = true;
  try {
    const {token} = await chrome.storage.local.get('token');
    if (!token) return;
    const window = await chrome.windows.getLastFocused();
    if (!window.focused || window.incognito) return;
    const [tab] = await chrome.tabs.query({active: true, windowId: window.id});
    let url = '';
    try {
      const parsed = new URL(tab?.url || '');
      if (['http:', 'https:'].includes(parsed.protocol)) {
        parsed.username = ''; parsed.password = ''; parsed.search = ''; parsed.hash = '';
        url = parsed.href;
      }
    } catch (_) { /* Internal browser pages have no public URL. */ }
    const agent = navigator.userAgent;
    const browser = agent.includes('Edg/') ? 'edge' : agent.includes('OPR/') ? 'opera' :
      navigator.brave ? 'brave' : 'chrome';
    const response = await fetch('http://127.0.0.1:38766/browser-activity', {
      method: 'POST', headers: {'Content-Type': 'application/json', 'Authorization': 'Bearer ' + token},
      body: JSON.stringify({browser, url}), signal: AbortSignal.timeout(4000)
    });
    const active = response.ok;
    await chrome.action.setBadgeText({text: active ? 'ON' : 'OFF'});
    await chrome.action.setBadgeBackgroundColor({color: active ? '#16804a' : '#6b7280'});
    await chrome.storage.local.set({status: active ? 'Faol havola ulashilmoqda' :
      response.status === 409 ? 'Student’da ulashish o‘chirilgan' : 'Token mos emas. Student’dan yangi token oling.'});
  } catch (_) {
    await chrome.action.setBadgeText({text: 'OFF'});
    await chrome.storage.local.set({status: 'Student dasturiga aloqa yo‘q'});
  } finally { running = false; }
}
async function ensureAlarm() {
  if (!await chrome.alarms.get('ustoz-refresh')) {
    await chrome.alarms.create('ustoz-refresh', {periodInMinutes: 0.5});
  }
}
chrome.tabs.onActivated.addListener(report);
chrome.tabs.onUpdated.addListener((_id, change) => {if (change.url || change.status === 'complete') report();});
chrome.windows.onFocusChanged.addListener(report);
chrome.alarms.onAlarm.addListener(report);
chrome.storage.onChanged.addListener((changes) => {if (changes.token) report();});
chrome.runtime.onInstalled.addListener(ensureAlarm);
chrome.runtime.onStartup.addListener(ensureAlarm);
ensureAlarm();
