// Only refresh the room area. Keep a pressed button in place until released.
async function refresh() {
  const current = document.querySelector('#live');
  if (current.dataset.phase === 'finished') return;
  try {
    const response = await fetch(location.pathname, {cache: 'no-store'});
    if (!response.ok) return location.replace('/');
    const html = await response.text();
    const next = new DOMParser().parseFromString(html, 'text/html').querySelector('#live');
    if (!current.querySelector(':active') && next.innerHTML !== current.innerHTML) {
      current.replaceWith(next);
    }
  } finally {
    setTimeout(refresh, 1000);
  }
}
setTimeout(refresh, 1000);
