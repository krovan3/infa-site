/* Домашнее задание на странице практики.
   Ученик вводит ФИО, проходит тест с таймером, получает протокол с баллом.
   Данные никуда не отправляются: результат остаётся в браузере, ученик
   сохраняет файл или печатает протокол. */
(function () {
  'use strict';

  var holder = document.getElementById('hw-quiz');
  if (!holder) return;

  var cfg;
  try { cfg = JSON.parse(holder.textContent); } catch (e) { return; }

  var TOTAL_QUESTIONS = 8;

  /* ------------------------------------------------------------- утилиты */

  function esc(s) {
    return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  }

  function rnd(min, max) { return Math.floor(Math.random() * (max - min + 1)) + min; }
  function pick(arr) { return arr[rnd(0, arr.length - 1)]; }

  function shuffle(arr) {
    var a = arr.slice();
    for (var i = a.length - 1; i > 0; i--) {
      var j = rnd(0, i);
      var t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  function norm(s) {
    return String(s == null ? '' : s)
      .toLowerCase()
      .replace(/ё/g, 'е')
      .replace(/\s+/g, ' ')
      .replace(/[.,;:!?]+$/g, '')
      .trim();
  }

  function fmt(n) {
    return String(n).replace('.', ',');
  }

  /* --------------------------------------------------------- генераторы */
  /* Вычислительные темы: вопросы строятся на лету, ответ считается здесь же. */

  var GENERATORS = {
    units: function () {
      var kind = rnd(1, 4);
      if (kind === 1) {
        var kb = pick([1, 2, 4, 8, 16]);
        return {
          q: 'Сколько байт в ' + kb + ' Кбайт?',
          type: 'number', answer: kb * 1024, explain: '1 Кбайт = 1024 байта.'
        };
      }
      if (kind === 2) {
        var n = pick([8, 16, 32, 64, 128, 256]);
        return {
          q: 'Мощность алфавита равна ' + n + '. Сколько бит весит один символ?',
          type: 'number', answer: Math.log2(n), explain: 'N = 2ⁱ, поэтому i = log₂N.'
        };
      }
      if (kind === 3) {
        var k = pick([16, 32, 64, 128, 256]);
        var i = pick([1, 2, 4, 8]);
        return {
          q: 'Текст содержит ' + k + ' символов, каждый весит ' + i + ' бит. Каков объём в битах?',
          type: 'number', answer: k * i, explain: 'I = K × i.'
        };
      }
      var bytes = pick([2, 4, 8, 16, 32]);
      return {
        q: 'Сколько бит в ' + bytes + ' байтах?',
        type: 'number', answer: bytes * 8, explain: '1 байт = 8 бит.'
      };
    },

    binary: function () {
      var kind = rnd(1, 3);
      if (kind === 1) {
        var n = pick([2, 4, 8, 16, 32]);
        return {
          q: 'Сколько различных кодовых комбинаций можно составить из ' + Math.log2(n) + ' бит?',
          type: 'number', answer: n, explain: 'Число комбинаций N = 2ⁱ.'
        };
      }
      if (kind === 2) {
        var letters = ['А', 'Б', 'В', 'Г'];
        var code = [];
        for (var j = 0; j < 4; j++) code.push(rnd(0, 1));
        var idx = code[0] * 2 + code[1];
        return {
          q: 'Буквы кодируются двумя битами: А = 00, Б = 01, В = 10, Г = 11. Какая буква закодирована как ' + code.join('') + '?',
          type: 'text', answer: letters[idx], explain: 'Первый бит — старший разряд номера буквы.'
        };
      }
      return {
        q: 'Сколько бит нужно, чтобы закодировать ' + 16 + ' различных символов?',
        type: 'number', answer: 4, explain: '2⁴ = 16.'
      };
    },

    graphics: function () {
      var w = pick([640, 800, 1024, 1280]);
      var h = pick([480, 600, 768, 1024]);
      var i = pick([4, 8, 16, 24]);
      var bits = w * h * i;
      return {
        q: 'Изображение ' + w + ' × ' + h + ' пикселей с глубиной цвета ' + i + ' бит. Каков объём в битах?',
        type: 'number', answer: bits, explain: 'V = ширина × высота × глубина цвета.'
      };
    },

    sound: function () {
      var f = pick([8000, 16000, 22050, 44100]);
      var i = pick([8, 16]);
      var t = pick([1, 2, 5, 10]);
      return {
        q: 'Звук записан с частотой ' + f + ' Гц, глубиной ' + i + ' бит, ' + t + ' с, один канал. Объём в битах?',
        type: 'number', answer: f * i * t, explain: 'V = частота × глубина × время × каналы.'
      };
    },

    speed: function () {
      var mb = pick([1, 2, 5, 10, 20]);
      var mbps = pick([2, 4, 8, 10, 20]);
      var seconds = Math.round((mb * 8) / mbps * 10) / 10;
      return {
        q: 'Файл ' + mb + ' Мбайт передаётся со скоростью ' + mbps + ' Мбит/с. Сколько секунд займёт передача?',
        type: 'number', answer: seconds, explain: 'Переводим Мбайты в Мбиты (×8) и делим на скорость.'
      };
    }
  };

  /* ------------------------------------------------------------- данные */

  function buildQuestions() {
    var manual = shuffle(cfg.manual || []);
    var made = [];
    var gen = cfg.generator && GENERATORS[cfg.generator] ? GENERATORS[cfg.generator] : null;

    if (gen) {
      for (var i = 0; i < 4; i++) made.push(gen());
      made = made.concat(manual.slice(0, TOTAL_QUESTIONS - made.length));
    } else {
      made = manual.slice(0, TOTAL_QUESTIONS);
    }

    // перемешиваем варианты ответов у вопросов с выбором
    made = made.map(function (q) {
      if (q.type !== 'choice' || !q.options) return q;
      var pairs = q.options.map(function (text, idx) { return { text: text, right: idx === q.answer }; });
      pairs = shuffle(pairs);
      return {
        q: q.q,
        type: 'choice',
        options: pairs.map(function (p) { return p.text; }),
        answer: pairs.map(function (p) { return p.right; }).indexOf(true),
        explain: q.explain
      };
    });

    return shuffle(made).slice(0, TOTAL_QUESTIONS);
  }

  /* ---------------------------------------------------------------- UI */

  var overlay = document.createElement('div');
  overlay.className = 'hw-overlay';
  overlay.hidden = true;
  overlay.innerHTML =
    '<div class="hw-panel" role="dialog" aria-modal="true" aria-labelledby="hw-title">' +
      '<button type="button" class="hw-close" aria-label="Закрыть">×</button>' +
      '<div class="hw-screen" data-screen="intro">' +
        '<h2 id="hw-title">Домашнее задание</h2>' +
        '<p class="hw-topic">' + esc(cfg.topic) + '</p>' +
        '<p class="hw-rules">' + (cfg.time || 20) + ' минут, ' + TOTAL_QUESTIONS + ' вопросов, ответы проверяются автоматически. ' +
        'Вопросы выбираются случайно из большого банка, поэтому у каждого ученика свой набор. ' +
        'Результат останется у вас: его можно распечатать или сохранить файлом.</p>' +
        '<label class="hw-label" for="hw-name">Фамилия и имя</label>' +
        '<input type="text" id="hw-name" class="hw-input" placeholder="Например: Иванов Пётр" autocomplete="off">' +
        '<p class="hw-error" id="hw-name-error" hidden>Введите фамилию и имя — протокол без них не примут.</p>' +
        '<div class="hw-actions">' +
          '<button type="button" class="btn btn-primary" data-hw-begin>Начать</button>' +
        '</div>' +
      '</div>' +
      '<div class="hw-screen" data-screen="quiz" hidden>' +
        '<div class="hw-bar">' +
          '<span class="hw-name-out"></span>' +
          '<span class="hw-timer" id="hw-timer">20:00</span>' +
          '<span class="hw-progress" id="hw-progress">1 / 8</span>' +
        '</div>' +
        '<div class="hw-questions" id="hw-questions"></div>' +
        '<div class="hw-actions">' +
          '<button type="button" class="btn btn-primary" data-hw-finish>Сдать работу</button>' +
        '</div>' +
      '</div>' +
      '<div class="hw-screen" data-screen="result" hidden>' +
        '<h2>Протокол</h2>' +
        '<div id="hw-protocol"></div>' +
        '<div class="hw-actions">' +
          '<button type="button" class="btn btn-primary" data-hw-print>🖨 Печать / PDF</button>' +
          '<button type="button" class="btn btn-ghost" data-hw-download>💾 Сохранить файл</button>' +
          '<button type="button" class="btn btn-ghost" data-hw-again>Пройти ещё раз</button>' +
        '</div>' +
      '</div>' +
    '</div>';
  document.body.appendChild(overlay);

  var panel = overlay.querySelector('.hw-panel');
  var screens = {
    intro: overlay.querySelector('[data-screen="intro"]'),
    quiz: overlay.querySelector('[data-screen="quiz"]'),
    result: overlay.querySelector('[data-screen="result"]')
  };

  var state = {
    name: '',
    questions: [],
    answers: [],
    startedAt: 0,
    timer: null,
    left: 0,
    finished: false
  };

  function showScreen(name) {
    Object.keys(screens).forEach(function (key) { screens[key].hidden = key !== name; });
  }

  function open() {
    overlay.hidden = false;
    document.body.classList.add('hw-open');
    showScreen('intro');
    var input = overlay.querySelector('#hw-name');
    setTimeout(function () { input.focus(); }, 30);
  }

  function close() {
    if (state.timer) { clearInterval(state.timer); state.timer = null; }
    overlay.hidden = true;
    document.body.classList.remove('hw-open', 'hw-result');
  }

  /* ------------------------------------------------------------- опрос */

  function renderQuestions() {
    var box = overlay.querySelector('#hw-questions');
    box.innerHTML = state.questions.map(function (q, idx) {
      var body = '';
      if (q.type === 'choice') {
        body = q.options.map(function (opt, oi) {
          return '<label class="hw-option"><input type="radio" name="hw-q' + idx + '" value="' + oi + '"> ' + esc(opt) + '</label>';
        }).join('');
      } else {
        body = '<input type="text" class="hw-input hw-answer" data-qi="' + idx + '" inputmode="' +
          (q.type === 'number' ? 'decimal' : 'text') + '" autocomplete="off" placeholder="Ответ">';
      }
      return '<div class="hw-question" data-qi="' + idx + '">' +
        '<div class="hw-qnum">Вопрос ' + (idx + 1) + '</div>' +
        '<div class="hw-qtext">' + esc(q.q) + '</div>' + body +
      '</div>';
    }).join('');

    box.addEventListener('change', syncAnswer);
    box.addEventListener('input', syncAnswer);
  }

  function syncAnswer(e) {
    var target = e.target;
    var holder = target.closest('.hw-question');
    if (!holder) return;
    var idx = Number(holder.getAttribute('data-qi'));
    if (target.type === 'radio') state.answers[idx] = Number(target.value);
    else state.answers[idx] = target.value;
  }

  function isAnswered(v) {
    return v !== undefined && v !== null && String(v).trim() !== '';
  }

  /* ------------------------------------------------------------- таймер */

  function paintTimer() {
    var m = Math.floor(state.left / 60);
    var s = state.left % 60;
    overlay.querySelector('#hw-timer').textContent = m + ':' + (s < 10 ? '0' : '') + s;
  }

  function startTimer() {
    state.left = (cfg.time || 20) * 60;
    paintTimer();
    state.timer = setInterval(function () {
      state.left -= 1;
      if (state.left <= 0) {
        state.left = 0;
        paintTimer();
        clearInterval(state.timer);
        state.timer = null;
        finish(true);
        return;
      }
      paintTimer();
    }, 1000);
  }

  /* ------------------------------------------------------------- проверка */

  function checkAnswer(q, given) {
    if (!isAnswered(given)) return false;
    if (q.type === 'choice') return Number(given) === q.answer;
    if (q.type === 'number') {
      var num = parseFloat(String(given).replace(',', '.').replace(/\s/g, ''));
      if (isNaN(num)) return false;
      return Math.abs(num - q.answer) < 0.011;
    }
    var accepted = Array.isArray(q.answer) ? q.answer : [q.answer];
    var g = norm(given);
    return accepted.some(function (a) { return norm(a) === g; });
  }

  function finish(auto) {
    if (state.finished) return;
    state.finished = true;
    if (state.timer) { clearInterval(state.timer); state.timer = null; }

    var spent = Math.max(1, Math.round((Date.now() - state.startedAt) / 1000));
    var right = 0;
    var rows = state.questions.map(function (q, idx) {
      var ok = checkAnswer(q, state.answers[idx]);
      if (ok) right += 1;
      var given = state.answers[idx];
      var givenText = q.type === 'choice' && isAnswered(given) ? q.options[Number(given)] : (isAnswered(given) ? given : '—');
      var rightText = q.type === 'choice' ? q.options[q.answer] : (Array.isArray(q.answer) ? q.answer[0] : q.answer);
      return { q: q, ok: ok, given: givenText, right: rightText };
    });

    var percent = Math.round((right / state.questions.length) * 100);
    var mark = percent >= 85 ? '5' : percent >= 70 ? '4' : percent >= 50 ? '3' : '2';
    var date = new Date();
    var dateText = date.toLocaleDateString('ru-RU') + ' ' + date.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });

    state.result = {
      name: state.name, right: right, total: state.questions.length,
      percent: percent, mark: mark, spent: spent, date: dateText, rows: rows, auto: !!auto
    };

    var protocol = overlay.querySelector('#hw-protocol');
    protocol.innerHTML =
      '<div class="hw-protocol">' +
        '<div class="hw-p-head"><b>Домашнее задание:</b> ' + esc(cfg.topic) + '</div>' +
        '<div class="hw-p-row"><span>Ученик</span><b>' + esc(state.name) + '</b></div>' +
        '<div class="hw-p-row"><span>Дата</span><b>' + dateText + '</b></div>' +
        '<div class="hw-p-row"><span>Результат</span><b>' + right + ' из ' + state.questions.length + ' (' + percent + '%)</b></div>' +
        '<div class="hw-p-row"><span>Отметка</span><b>' + mark + '</b></div>' +
        '<div class="hw-p-row"><span>Время</span><b>' + Math.floor(spent / 60) + ' мин ' + (spent % 60) + ' с</b></div>' +
        (auto ? '<div class="hw-p-note">Время вышло — работа сдана автоматически.</div>' : '') +
        '<div class="hw-p-errors">' +
          rows.map(function (r, i) {
            return '<div class="hw-p-error ' + (r.ok ? 'ok' : 'bad') + '">' +
              '<div class="hw-p-q">' + (r.ok ? '✓ ' : '✗ ') + (i + 1) + '. ' + esc(r.q.q) + '</div>' +
              '<div>Ответ ученика: <b>' + esc(r.given) + '</b></div>' +
              (r.ok ? '' : '<div>Верно: <b>' + esc(r.right) + '</b>' + (r.q.explain ? ' — ' + esc(r.q.explain) : '') + '</div>') +
            '</div>';
          }).join('') +
        '</div>' +
      '</div>';

    showScreen('result');
    document.body.classList.add('hw-result');
  }

  /* ------------------------------------------------------------- файл */

  function download() {
    var r = state.result;
    var lines = [
      'ДОМАШНЕЕ ЗАДАНИЕ',
      'Тема: ' + cfg.topic,
      'Ученик: ' + r.name,
      'Дата: ' + r.date,
      'Результат: ' + r.right + ' из ' + r.total + ' (' + r.percent + '%)',
      'Отметка: ' + r.mark,
      'Время: ' + Math.floor(r.spent / 60) + ' мин ' + (r.spent % 60) + ' с',
      '',
      'Вопросы и ответы:'
    ];
    r.rows.forEach(function (row, i) {
      lines.push((i + 1) + '. ' + row.q.q);
      lines.push('   Ответ: ' + row.given + (row.ok ? '  [верно]' : ''));
      if (!row.ok) lines.push('   Верно: ' + row.right);
    });

    var blob = new Blob([lines.join('\r\n')], { type: 'text/plain;charset=utf-8' });
    var a = document.createElement('a');
    var safeName = r.name.replace(/[^\wа-яА-ЯёЁ\s-]/g, '').replace(/\s+/g, '_');
    a.href = URL.createObjectURL(blob);
    a.download = 'ДЗ_' + safeName + '_' + (cfg.num || '') + '.txt';
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 1000);
  }

  /* ------------------------------------------------------------- события */

  function begin() {
    var input = overlay.querySelector('#hw-name');
    var name = input.value.trim();
    var error = overlay.querySelector('#hw-name-error');
    if (name.split(/\s+/).length < 2 || name.length < 5) {
      error.hidden = false;
      input.focus();
      return;
    }
    error.hidden = true;
    state.name = name;
    state.questions = buildQuestions();
    state.answers = [];
    state.startedAt = Date.now();
    state.finished = false;
    overlay.querySelector('.hw-name-out').textContent = name;
    overlay.querySelector('#hw-progress').textContent = '1 / ' + state.questions.length;
    renderQuestions();
    showScreen('quiz');
    startTimer();
    panel.scrollTop = 0;
  }

  overlay.addEventListener('click', function (e) {
    var t = e.target;
    if (t.closest('[data-hw-begin]')) { begin(); return; }
    if (t.closest('[data-hw-finish]')) { finish(false); return; }
    if (t.closest('[data-hw-print]')) { window.print(); return; }
    if (t.closest('[data-hw-download]')) { download(); return; }
    if (t.closest('[data-hw-again]')) {
      document.body.classList.remove('hw-result');
      state.finished = false;
      state.questions = [];
      state.answers = [];
      showScreen('intro');
      return;
    }
    if (t.closest('.hw-close') || t === overlay) close();
  });

  overlay.querySelector('#hw-name').addEventListener('keydown', function (e) {
    if (e.key === 'Enter') begin();
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && !overlay.hidden) close();
  });

  document.querySelectorAll('[data-hw-start]').forEach(function (btn) {
    btn.addEventListener('click', function (e) { e.preventDefault(); open(); });
  });

  /* ------------------------------------------------- печать заданий из банка */

  function buildWorksheet(withAnswers) {
    var pool = shuffle((cfg.manual || []).slice()).slice(0, TOTAL_QUESTIONS);
    if (!pool.length) return '';

    var html = '<div class="ws-panel">' +
      '<div class="ws-title">' + esc(cfg.topic) + '</div>' +
      '<div class="ws-sub">' + (cfg.time || 15) + ' минут · ' + pool.length + ' вопросов</div>' +
      '<div class="ws-fields">Фамилия, имя: ______________________________ &nbsp; Класс: ______ &nbsp; Дата: ____________</div>' +
      '<ol class="ws-list">';

    pool.forEach(function (q) {
      html += '<li><div class="ws-q">' + esc(q.q) + '</div>';
      if (q.type === 'choice') {
        html += '<div class="ws-opts">' + q.options.map(function (opt, i) {
          return '<span>' + 'абвгде'.charAt(i) + ') ' + esc(opt) + '</span>';
        }).join('') + '</div>';
      }
      html += '<div class="ws-line">Ответ: ______________________________________________</div></li>';
    });

    html += '</ol>';

    if (withAnswers) {
      html += '<div class="ws-answers"><b>Ответы:</b><ol>';
      pool.forEach(function (q) {
        var a = q.type === 'choice' ? q.options[q.answer] : (Array.isArray(q.answer) ? q.answer[0] : q.answer);
        html += '<li>' + esc(String(a)) + '</li>';
      });
      html += '</ol></div>';
    }

    html += '</div>';
    return html;
  }

  function printFromBank(withAnswers) {
    var sheet = document.getElementById('ws-overlay');
    if (!sheet) {
      sheet = document.createElement('div');
      sheet.id = 'ws-overlay';
      sheet.className = 'ws-overlay';
      document.body.appendChild(sheet);
    }
    sheet.innerHTML = buildWorksheet(!!withAnswers);
    document.body.classList.add('ws-print');
    window.print();
  }

  window.addEventListener('afterprint', function () {
    document.body.classList.remove('ws-print');
  });

  window.printFromBank = printFromBank;

  if (/[?&]hw=1/.test(location.search)) open();
})();
