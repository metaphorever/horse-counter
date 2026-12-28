// The send form on /count and /submissions: Enter in a text box must not press the first
// button, which would queue the post on Tumblr.
document.querySelectorAll('.send-form').forEach(function (form) {
  form.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && e.target.matches('input[type="text"]')) e.preventDefault();
  });
});
