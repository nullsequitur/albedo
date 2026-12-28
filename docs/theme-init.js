(function () {
  var saved = null;
  try { saved = localStorage.getItem('albedo-flavor'); } catch (e) {}
  var valid = ['albedo-umbra', 'albedo-penumbra', 'albedo-antumbra', 'albedo-corona'];
  var initial = valid.indexOf(saved) >= 0
    ? saved
    : (window.matchMedia && window.matchMedia('(prefers-color-scheme: light)').matches ? 'albedo-antumbra' : 'albedo-umbra');
  document.documentElement.setAttribute('data-theme', initial);
})();
