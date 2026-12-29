const endpoint = '/api/generate';
const form = document.querySelector('form');
const button = document.querySelector('button');
const result = document.querySelector('#result');
let key;
form.onsubmit = async event => {
  event.preventDefault();
  button.disabled = true;
  key ||= Array.from(crypto.getRandomValues(new Uint8Array(16)), b => b.toString(16).padStart(2, '0')).join('');
  const headers = {Authorization:'Bearer '+form.querySelector('input').value};
  try {
    const reply = await fetch(endpoint, {method:'POST', headers:{...headers,'Idempotency-Key':key}});
    if (!reply.ok) throw Error('Request rejected ('+reply.status+'). Check token or credits.');
    const {id} = await reply.json();
    while (true) {
      const response = await fetch('/api/jobs/'+id, {headers});
      if (!response.ok) throw Error('Status unavailable. Retry this job.');
      const job = await response.json();
      result.textContent = id+' · '+job.state+' · attempt '+job.attempt;
      if (['done','failed'].includes(job.state)) break;
      await new Promise(resolve => setTimeout(resolve,2000));
    }
    key = null;
  } catch (error) {
    result.textContent = error.message;
  } finally {
    button.disabled = false;
    button.textContent = key ? 'Retry request' : 'Generate video';
  }
};
