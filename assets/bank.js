/* Банк заданий на странице практики: показывает ВСЕ вопросы из банка темы,
   каждый можно проверить отдельно. ДЗ при этом берёт случайные 8. */
(function () {
  'use strict';

  var holder = document.getElementById('hw-quiz');
  var box = document.getElementById('hw-bank');
  if (!holder || !box) return;

  var cfg;
  try { cfg = JSON.parse(holder.textContent); } catch (e) { return; }

  var questions = cfg.manual || [];
  if (!questions.length) return;

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function norm(s) {
    return String(s == null ? '' : s)
      .toLowerCase()
      .replace(/ё/g, 'е')
      .replace(/\s+/g, ' ')
      .replace(/[.,;:!?]+$/g, '')
      .trim();
  }

  function isAnswer(q, value) {
    if (value === null || value === undefined || String(value).trim() === '') return false;
    if (q.type === 'choice') return Number(value) === q.answer;
    if (q.type === 'number') {
      var num = parseFloat(String(value).replace(',', '.').replace(/\s/g, ''));
      return !isNaN(num) && Math.abs(num - q.answer) < 0.011;
    }
    var accepted = Array.isArray(q.answer) ? q.answer : [q.answer];
    return accepted.some(function (a) { return norm(a) === norm(value); });
  }

  function rightText(q) {
    if (q.type === 'choice') return q.options[q.answer];
    return Array.isArray(q.answer) ? q.answer[0] : q.answer;
  }

  var solved = 0;
  var total = questions.length;

  box.innerHTML =
    '<div class="bank-head">' +
      '<div>' +
        '<div class="bank-kicker">Тренировка</div>' +
        '<h2>Банк заданий: ' + total + ' вопросов</h2>' +
        '<p>Разберите все задания темы — каждое проверяется отдельно. В домашнем задании из этого банка случайно выбираются 8.</p>' +
      '</div>' +
      '<div class="bank-counter" id="bank-counter">решено 0 из ' + total + '</div>' +
    '</div>' +
    '<div class="bank-list" id="bank-list"></div>';

  var list = box.querySelector('#bank-list');
  var counter = box.querySelector('#bank-counter');

  questions.forEach(function (q, idx) {
    var item = document.createElement('div');
    item.className = 'bank-item';
    item.setAttribute('data-idx', String(idx));

    var body = '';
    if (q.type === 'choice') {
      body = q.options.map(function (opt, oi) {
        return '<label class="bank-opt"><input type="radio" name="bank-q' + idx + '" value="' + oi + '"> ' + esc(opt) + '</label>';
      }).join('');
    } else {
      body = '<input type="text" class="bank-input" data-input="' + idx + '" autocomplete="off" placeholder="Ответ" inputmode="' +
        (q.type === 'number' ? 'decimal' : 'text') + '">';
    }

    item.innerHTML =
      '<div class="bank-qnum">Задание ' + (idx + 1) + '</div>' +
      '<div class="bank-qtext">' + esc(q.q) + '</div>' +
      body +
      '<div class="bank-row">' +
        '<button type="button" class="btn btn-primary bank-check" data-check="' + idx + '">Проверить</button>' +
        '<span class="bank-feedback" data-feedback="' + idx + '"></span>' +
      '</div>' +
      '<div class="bank-explain" data-explain="' + idx + '"></div>';

    list.appendChild(item);

    var btn = item.querySelector('[data-check]');
    function check() {
      if (item.classList.contains('bank-done')) return;
      var value = null;
      if (q.type === 'choice') {
        var checked = item.querySelector('input[type=radio]:checked');
        value = checked ? checked.value : null;
      } else {
        value = item.querySelector('.bank-input').value;
      }

      var ok = isAnswer(q, value);
      item.classList.add('bank-done', ok ? 'bank-ok' : 'bank-bad');
      item.querySelector('.bank-feedback').textContent = ok ? '✓ Верно' : '✗ Неверно';
      item.querySelector('.bank-feedback').className = 'bank-feedback ' + (ok ? 'good' : 'bad');
      var explain = item.querySelector('[data-explain="' + idx + '"]');
      if (!ok) explain.textContent = 'Верный ответ: ' + rightText(q) + (q.explain ? ' — ' + q.explain : '');
      else explain.textContent = q.explain || '';
      btn.textContent = 'Проверено';
      btn.disabled = true;
      item.querySelectorAll('input').forEach(function (i) { i.disabled = true; });

      if (ok) { solved += 1; counter.textContent = 'решено ' + solved + ' из ' + total; }
    }

    btn.addEventListener('click', check);
    item.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') check();
    });
  });
})();
