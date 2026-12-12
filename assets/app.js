/* Информатика — школьный сайт: общий клиентский скрипт.
   Тема, мобильное меню, отметка «изучено» и прогресс по курсу. */
(function () {
  'use strict';

  var STORE_THEME = 'infa.theme';
  var STORE_PROGRESS = 'infa.done';

  /* ------------------------------------------------------------------ theme */

  function preferredTheme() {
    var saved = null;
    try { saved = localStorage.getItem(STORE_THEME); } catch (e) { /* приватный режим */ }
    if (saved === 'light' || saved === 'dark') return saved;
    return window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    var btn = document.querySelector('.theme-toggle');
    if (btn) {
      btn.setAttribute('aria-label', theme === 'dark' ? 'Включить светлую тему' : 'Включить тёмную тему');
      btn.setAttribute('title', theme === 'dark' ? 'Светлая тема' : 'Тёмная тема');
    }
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', theme === 'dark' ? '#0e1016' : '#f7f8fb');
  }

  applyTheme(preferredTheme());

  document.addEventListener('click', function (e) {
    var btn = e.target.closest ? e.target.closest('.theme-toggle') : null;
    if (!btn) return;
    var next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    try { localStorage.setItem(STORE_THEME, next); } catch (err) { /* игнорируем */ }
    applyTheme(next);
  });

  /* ------------------------------------------------------------------- menu */

  var burger = document.querySelector('.nav-burger');
  var nav = document.querySelector('.topnav');
  if (burger && nav) {
    burger.addEventListener('click', function () {
      var open = nav.classList.toggle('is-open');
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    nav.addEventListener('click', function (e) {
      if (e.target.closest && e.target.closest('a')) {
        nav.classList.remove('is-open');
        burger.setAttribute('aria-expanded', 'false');
      }
    });
  }

  /* --------------------------------------------------------------- progress */

  function readDone() {
    try {
      var raw = localStorage.getItem(STORE_PROGRESS);
      var parsed = raw ? JSON.parse(raw) : {};
      return parsed && typeof parsed === 'object' ? parsed : {};
    } catch (e) { return {}; }
  }

  function saveDone(data) {
    try { localStorage.setItem(STORE_PROGRESS, JSON.stringify(data)); } catch (e) { /* игнорируем */ }
  }

  var pageKey = document.body.getAttribute('data-lesson-key');
  var doneBtn = document.querySelector('.mark-done');

  if (pageKey && doneBtn) {
    var done = readDone();
    if (done[pageKey]) doneBtn.setAttribute('aria-pressed', 'true');

    doneBtn.addEventListener('click', function () {
      var all = readDone();
      var now = !(all[pageKey]);
      if (now) all[pageKey] = 1; else delete all[pageKey];
      saveDone(all);
      doneBtn.setAttribute('aria-pressed', now ? 'true' : 'false');
      var label = doneBtn.querySelector('.label');
      if (label) label.textContent = now ? 'Изучено' : 'Отметить изученным';
      updateProgress();
    });
  }

  function updateProgress() {
    var bar = document.querySelector('.progress-bar > span');
    var counter = document.querySelector('[data-progress-counter]');
    if (!bar && !counter) return;

    var scope = document.querySelector('[data-progress-scope]');
    if (!scope) return;

    var items = scope.querySelectorAll('[data-topic]');
    if (!items.length) return;

    var all = readDone();
    var total = items.length;
    var count = 0;
    items.forEach(function (el) {
      var key = el.getAttribute('data-topic');
      var isDone = !!all[key];
      if (isDone) count += 1;
      el.classList.toggle('is-done', isDone);
      var tick = el.querySelector('.topic-state');
      if (tick) tick.textContent = isDone ? '✓' : '';
    });

    var pct = Math.round((count / total) * 100);
    if (bar) bar.style.width = pct + '%';
    if (counter) counter.textContent = count + ' из ' + total + ' (' + pct + '%)';
  }

  updateProgress();

  /* ------------------------------------------------- вычисление «текущая тема» */

  var sideLinks = document.querySelectorAll('.topic-list a');
  if (sideLinks.length && pageKey) {
    sideLinks.forEach(function (a) {
      if (a.getAttribute('data-topic') === pageKey) a.classList.add('is-active');
    });
  }
})();
