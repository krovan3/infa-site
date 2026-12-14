/* Поиск по темам сайта: работает на статическом индексе search.json */
(function () {
  'use strict';

  var input = document.getElementById('q');
  var box = document.getElementById('results');
  var hint = document.getElementById('hint');
  if (!input || !box) return;

  var items = [];
  var loaded = false;

  function norm(s) {
    return String(s == null ? '' : s)
      .toLowerCase()
      .replace(/ё/g, 'е')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function card(item) {
    var heads = (item.h || []).slice(0, 3).map(function (h) {
      return '<span class="search-tag">' + esc(h) + '</span>';
    }).join('');

    return '<article class="search-card">' +
      '<div class="search-top"><span class="badge grade' + esc(item.g) + '">' + esc(item.g) + ' класс</span>' +
      '<span class="search-num">§ ' + esc(item.n) + '</span></div>' +
      '<h3><a href="' + esc(item.g) + '-class/' + esc(item.s) + '/theory.html">' + esc(item.t) + '</a></h3>' +
      '<p>' + esc(item.d) + '</p>' +
      (heads ? '<div class="search-tags">' + heads + '</div>' : '') +
      '<div class="search-links">' +
        '<a href="' + esc(item.g) + '-class/' + esc(item.s) + '/theory.html">📖 Теория</a>' +
        '<a href="' + esc(item.g) + '-class/' + esc(item.s) + '/practice.html">🎯 Практика</a>' +
      '</div>' +
    '</article>';
  }

  function run() {
    if (!loaded) return;
    var q = norm(input.value);

    if (q.length < 2) {
      box.innerHTML = '';
      hint.textContent = 'Введите хотя бы два символа. Всего тем: ' + items.length + '.';
      return;
    }

    var words = q.split(' ');
    var found = items.filter(function (item) {
      var hay = norm([item.t, item.d, (item.h || []).join(' '), item.n].join(' '));
      return words.every(function (w) { return hay.indexOf(w) !== -1; });
    });

    if (!found.length) {
      box.innerHTML = '';
      hint.textContent = 'Ничего не нашлось. Попробуйте другое слово — например, «цикл» или «файл».';
      return;
    }

    hint.textContent = 'Найдено тем: ' + found.length;
    box.innerHTML = found.slice(0, 40).map(card).join('');
  }

  fetch('search.json')
    .then(function (r) { return r.json(); })
    .then(function (data) { items = data; loaded = true; run(); })
    .catch(function () {
      hint.textContent = 'Индекс поиска не загрузился. Откройте сайт через сервер, а не как файл.';
    });

  input.addEventListener('input', run);
  input.focus();
})();
