const find = id => document.getElementById(id);
const form = document.querySelector('form');
let token;
function cards(id, values) {
  find(id).replaceChildren();
  for (const [label, value] of Object.entries(values)) {
    const card = document.createElement('article');
    const number = document.createElement('strong');
    number.textContent = value;
    card.append(label, number);
    find(id).append(card);
  }
}
async function refresh() {
  try {
    const res = await fetch('/ops', {headers: {Authorization: 'Bearer '+token}});
    if (!res.ok) throw Error('Check access or connection');
    const m = await res.json();
    announce(m.alerts.join(" · "));
    form.hidden = true;
    find('board').hidden = false;
    find('clock').textContent = new Date().toLocaleTimeString()+' · LIVE';
    find('alert').className = m.alerts.length ? 'red' : '';
    find('alert').textContent = m.alerts.length ? 'FIRING   /   '+m.alerts.join('   ·   ') : 'No active alerts';
    cards('jobs', {Queued:m.queued, Running:m.running, Completed:m.done, 'Failed %':m.failure, Worker:m.worker, Probe:m.probe});
    cards('http', {'Requests / s':m.rps, 'Mean ms':m.latency,'5xx %':m.error, Denied:m.denied, Throttled:m.blocked});
    const bars = find('bars');
    const bar = document.createElement('i');
    bar.style.height = Math.min(100, 2+m.queued*2)+'%';
    bar.title = m.queued+' waiting';
    bars.append(bar);
    if (bars.children.length > 50) bars.firstChild.remove();
    setTimeout(refresh, 2000);
  } catch {
    find('board').hidden = true;
    form.hidden = false;
    find('clock').textContent = 'Disconnected · check token';
    announce("Dashboard disconnected");
  }
}
form.onsubmit = e => {
  e.preventDefault();
  token = form.querySelector('input').value;
  form.reset();
  refresh();
};

let lastAlert = '';
find('notify').onclick = async () => {
  if (!('Notification' in window)) {
    find('notify').textContent = 'Notifications unsupported';
    return;
  }
  const permission = await Notification.requestPermission();
  find('notify').textContent = permission === 'granted' ? 'Desktop alerts on' : 'Desktop alerts blocked';
};
function announce(message) {
  if (message === lastAlert) return;
  lastAlert = message;
  if ('Notification' in window && Notification.permission === 'granted') {
    try { new Notification('Frame monitor', {body: message || 'Alerts cleared', tag: 'studio'}); }
    catch { find('notify').textContent = 'Desktop notifications unavailable'; }
  }
}
