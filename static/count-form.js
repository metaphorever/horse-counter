// The send form on /count and /submissions: Enter in a text box must not press the first
// button, which would queue the post on Tumblr.
document.querySelectorAll('.send-form').forEach(function (form) {
  form.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && e.target.matches('input[type="text"]')) e.preventDefault();
  });
});

// How full the Tumblr queue is. Tumblr can be slow, so the page doesn't wait for it.
(function () {
  var box = document.querySelector('.queue-numbers');
  if (!box) return;
  var text = box.querySelector('span'), button = box.querySelector('button');
  function load(url) {
    text.textContent = 'Checking the Tumblr queue…';
    button.hidden = true;
    fetch(url)
      .then(function (r) { if (!r.ok) throw r.status; return r.json(); })
      .then(function (data) { text.textContent = data.line; })
      .catch(function () { text.textContent = "Couldn't get the queue numbers."; })
      .then(function () { button.hidden = false; });
  }
  button.addEventListener('click', function () { load(box.dataset.url + '?refresh=1'); });
  box.hidden = false;
  load(box.dataset.url);
})();
