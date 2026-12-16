#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Сборка статического сайта «Информатика».

Источники (папка content/):
    content/topics.json                          — структура: классы, главы, темы
    content/<класс>/<тема>/theory.md             — теория
    content/<класс>/<тема>/practice.md           — практика

Результат: готовые HTML-страницы рядом с исходниками (index.html, 7-class/...).

Запуск:
    python tools/build.py            # собрать сайт
    python tools/build.py --check    # собрать и проверить ссылки
"""

import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "content"

FAVICON = (
    "data:image/svg+xml,"
    "%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E"
    "%3Crect width='100' height='100' rx='22' fill='%230f172a'/%3E"
    "%3Ctext x='50' y='70' font-size='56' text-anchor='middle' fill='%2338bdf8'"
    " font-family='Segoe UI, Arial' font-weight='bold'%3E%D0%98%3C/text%3E%3C/svg%3E"
)

CALLBACK_ICONS = {
    "note": "note",
    "warning": "warning",
    "important": "important",
    "formula": "formula",
    "example": "example",
    "task": "task",
}


# --------------------------------------------------------------------------- #
#  Markdown → HTML
# --------------------------------------------------------------------------- #

def inline(text):
    """Инлайн-разметка: `код`, **жирный**, *курсив*, [ссылка](url).

    Код временно заменяется на плейсхолдеры, чтобы звёздочки внутри него
    не участвовали в разборе курсива и жирного.
    """
    text = html.escape(text, quote=False)
    code_spans = []

    def stash(match):
        code_spans.append(match.group(1))
        return "\x00%d\x00" % (len(code_spans) - 1)

    text = re.sub(r"`([^`]+)`", stash, text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<i>\1</i>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\x00(\d+)\x00", lambda m: "<code>%s</code>" % code_spans[int(m.group(1))], text)
    return text


class Renderer(object):
    """Превращает текст в HTML в стиле сайта."""

    def __init__(self):
        self.out = []
        self.divs = []          # стек открытых div-блоков
        self.in_theory = False
        self.warnings = []

    # -- служебное ---------------------------------------------------------

    def _close_divs(self, keep=0):
        while len(self.divs) > keep:
            self.out.append("</div>")
            self.divs.pop()

    def _close_theory(self):
        if self.in_theory:
            self.out.append("</div>")
            self.in_theory = False

    # -- блоки -------------------------------------------------------------

    def open_div(self, kind, title):
        if kind == "answer":
            self.out.append('<details class="answer">')
            self.out.append("<summary>Показать ответ</summary>")
        elif kind == "task":
            self.out.append('<div class="task">')
            if title:
                self.out.append('<span class="task-num">%s</span>' % inline(title))
        elif kind == "example":
            self.out.append('<div class="example">')
            if title:
                self.out.append('<div class="example-title">%s</div>' % inline(title))
        elif kind == "formula":
            self.out.append('<div class="formula">')
        else:
            self.out.append('<div class="%s">' % kind)
        self.divs.append(kind)

    def close_div(self):
        if not self.divs:
            self.warnings.append("лишний закрывающий :::")
            return
        kind = self.divs.pop()
        self.out.append("</details>" if kind == "answer" else "</div>")

    def heading(self, level, text):
        if level == 2:
            self._close_divs()
            self._close_theory()
            self.out.append('<div class="theory-block">')
            self.out.append("<h2>%s</h2>" % inline(text))
            self.in_theory = True
        else:
            self.out.append("<h3>%s</h3>" % inline(text))

    def paragraph(self, lines):
        text = " ".join(l.strip() for l in lines).strip()
        if not text:
            return
        cls = "is-formula" if self.divs and self.divs[-1] == "formula" else ""
        if cls:
            self.out.append("%s" % inline(text))
        else:
            self.out.append("<p>%s</p>" % inline(text))

    def list_block(self, items, ordered):
        tag = "ol" if ordered else "ul"
        self.out.append("<%s>" % tag)
        for item in items:
            self.out.append("<li>%s</li>" % inline(item))
        self.out.append("</%s>" % tag)

    def table(self, rows):
        head, body = rows[0], rows[1:]
        self.out.append('<div class="table-wrap"><table>')
        self.out.append("<thead><tr>%s</tr></thead>" % "".join("<th>%s</th>" % inline(c) for c in head))
        self.out.append("<tbody>")
        for row in body:
            self.out.append("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in row))
        self.out.append("</tbody></table></div>")

    def code(self, lines, lang):
        self.out.append("<pre><code>%s</code></pre>" % html.escape("\n".join(lines)))

    def quote(self, lines):
        text = " ".join(l.strip() for l in lines)
        self.out.append("<blockquote><p>%s</p></blockquote>" % inline(text))

    # -- основной разбор ----------------------------------------------------

    def render(self, text):
        lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        i = 0
        n = len(lines)

        while i < n:
            line = lines[i]
            stripped = line.strip()

            if not stripped:
                i += 1
                continue

            # комментарий-заготовка
            if stripped.startswith("<!--"):
                while i < n and "-->" not in lines[i]:
                    i += 1
                i += 1
                continue

            # заголовки
            m = re.match(r"^(#{2,3})\s+(.*)$", stripped)
            if m:
                self.heading(len(m.group(1)), m.group(2).strip())
                i += 1
                continue

            # горизонтальная линия
            if stripped in ("---", "***", "___"):
                self.out.append("<hr>")
                i += 1
                continue

            # блок ::: тип [заголовок]
            m = re.match(r"^:::\s*([a-zA-Zа-яА-Я\-]*)\s*(.*)$", stripped)
            if m:
                kind = (m.group(1) or "").strip().lower()
                title = m.group(2).strip()
                if not kind or kind == "end":
                    self.close_div()
                elif kind in CALLBACK_ICONS or kind == "answer":
                    self.open_div(kind, title)
                else:
                    self.warnings.append("неизвестный блок ::: %s" % kind)
                i += 1
                continue

            # код
            if stripped.startswith("```"):
                lang = stripped[3:].strip()
                i += 1
                buf = []
                while i < n and not lines[i].strip().startswith("```"):
                    buf.append(lines[i])
                    i += 1
                i += 1
                self.code(buf, lang)
                continue

            # списки
            if re.match(r"^[-*]\s+", stripped) or re.match(r"^\d+[.)]\s+", stripped):
                ordered = bool(re.match(r"^\d+[.)]\s+", stripped))
                items = []
                while i < n:
                    s = lines[i].strip()
                    mm = re.match(r"^(?:[-*]|\d+[.)])\s+(.*)$", s)
                    if mm:
                        items.append(mm.group(1).rstrip())
                        i += 1
                    elif s and lines[i].startswith(("  ", "\t")) and items:
                        items[-1] += " " + s
                        i += 1
                    else:
                        break
                self.list_block(items, ordered)
                continue

            # таблица
            if stripped.startswith("|"):
                rows = []
                while i < n and lines[i].strip().startswith("|"):
                    raw = lines[i].strip().strip("|")
                    cells = [c.strip() for c in raw.split("|")]
                    if not re.match(r"^:?-{2,}:?$", cells[0].replace(" ", "")):
                        rows.append(cells)
                    i += 1
                if rows:
                    width = max(len(r) for r in rows)
                    rows = [r + [""] * (width - len(r)) for r in rows]
                    self.table(rows)
                continue

            # цитата
            if stripped.startswith(">"):
                buf = []
                while i < n and lines[i].strip().startswith(">"):
                    buf.append(lines[i].strip()[1:].strip())
                    i += 1
                self.quote(buf)
                continue

            # абзац
            buf = []
            while i < n:
                s = lines[i].strip()
                if not s:
                    break
                if s.startswith(("##", "###", ":::", "```", "|", ">")):
                    break
                if re.match(r"^[-*]\s+", s) or re.match(r"^\d+[.)]\s+", s):
                    break
                buf.append(s)
                i += 1
            self.paragraph(buf)

        self._close_divs()
        self.warnings.extend(["незакрытый блок :::" for _ in self.divs])
        self._close_divs()
        self._close_theory()

        if self.warnings:
            for w in self.warnings:
                print("  ! %s" % w)
        return "\n".join(self.out)


def render_md(text):
    return Renderer().render(text)


# --------------------------------------------------------------------------- #
#  Шаблоны страниц
# --------------------------------------------------------------------------- #

def head(title, rel, desc=""):
    desc_html = '\n<meta name="description" content="%s">' % html.escape(desc, quote=True) if desc else ""
    return (
        "<!DOCTYPE html>\n"
        '<html lang="ru">\n'
        "<head>\n"
        '<meta charset="UTF-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        "<title>%s</title>%s\n"
        '<link rel="stylesheet" href="%sassets/style.css">\n'
        '<link rel="icon" href="%s">\n'
        "</head>\n" % (html.escape(title), desc_html, rel, FAVICON)
    )


def lesson_page(title, num, grade_num, desc, body, rel, kind, pager="", quiz=None):
    kind_label = "теория" if kind == "theory" else "практика"
    sub_label = "базовый уровень" if kind == "theory" else "практика"
    if kind == "theory":
        cta = '<a href="practice.html" class="practice-btn">🎯 Перейти к практике</a>'
        toolbar = (
            '<div class="print-toolbar">\n'
            '  <button type="button" class="btn btn-ghost" onclick="window.print()">🖨 Печать конспекта</button>\n'
            "</div>\n"
        )
        print_head = (
            '<div class="print-only print-head">\n'
            '  <div class="ph-title">%s</div>\n'
            '  <div class="ph-sub">§ %s · %s класс · конспект</div>\n'
            "</div>\n" % (html.escape(title), num, grade_num)
        )
    else:
        cta = '<a href="theory.html" class="practice-btn secondary">📖 Вернуться к теории</a>'
        toolbar = (
            '<div class="print-toolbar">\n'
            '  <button type="button" class="btn btn-ghost" onclick="printTasks(false)">🖨 Задания для печати</button>\n'
            '  <button type="button" class="btn btn-ghost" onclick="printTasks(true)">🗝 Печать с ответами</button>\n'
            + (
                '  <button type="button" class="btn btn-primary" data-hw-start>📝 Сдать как домашнее задание</button>\n'
                if quiz else ""
            )
            + "</div>\n"
        )
        print_head = (
            '<div class="print-only print-head">\n'
            '  <div class="ph-title">%s</div>\n'
            '  <div class="ph-sub">§ %s · %s класс · практика</div>\n'
            '  <div class="ph-fields">Фамилия, имя: ______________________________   Класс: ______   Дата: ____________</div>\n'
            "</div>\n" % (html.escape(title), num, grade_num)
        )

    print_script = (
        "<script>\n"
        "function openAnswers(state) {\n"
        "  var list = document.querySelectorAll('details.answer');\n"
        "  for (var i = 0; i < list.length; i++) list[i].open = state;\n"
        "}\n"
        "function printTasks(withAnswers) {\n"
        "  if (typeof window.printFromBank === 'function') {\n"
        "    window.printFromBank(!!withAnswers);\n"
        "    return;\n"
        "  }\n"
        "  document.body.classList.toggle('print-with-answers', !!withAnswers);\n"
        "  openAnswers(!!withAnswers);\n"
        "  window.print();\n"
        "}\n"
        "if (/[?&]answers=1/.test(location.search)) {\n"
        "  document.body.classList.add('print-with-answers');\n"
        "  openAnswers(true);\n"
        "}\n"
        "</script>\n"
        if kind == "practice" else ""
    )

    page = head("%s — %s класс · Информатика" % (title, grade_num), rel, desc)
    page += "<body>\n"
    page += print_head
    page += '<div class="container">\n'
    page += '<a href="../index.html" class="back">← К темам %s класса</a>\n' % grade_num
    page += '<a href="../../index.html" class="back">← На главную</a>\n'
    page += "<h1>%s</h1>\n" % html.escape(title)
    page += '<p class="subtitle">§ %s · %s класс · %s</p>\n' % (num, grade_num, sub_label)
    page += toolbar
    page += body + "\n"
    if kind == "practice" and quiz:
        page += '<section class="hw-bank" id="hw-bank"></section>\n'
    page += cta + "\n"
    page += pager + "\n"
    page += "</div>\n"
    page += print_script
    if quiz:
        quiz_json = json.dumps(quiz, ensure_ascii=False).replace("</", "<\\/")
        page += '<script id="hw-quiz" type="application/json">%s</script>\n' % quiz_json
        page += '<script src="../../assets/homework.js"></script>\n'
        page += '<script src="../../assets/bank.js"></script>\n'
    page += "</body>\n</html>\n"
    return page


def pager_html(prev_t, next_t):
    left = (
        '<a href="../%s/theory.html"><span class="dir">Предыдущая тема</span>%s</a>'
        % (prev_t["slug"], html.escape(prev_t["title"]))
        if prev_t else '<span style="flex:1 1 200px"></span>'
    )
    right = (
        '<a class="next" href="../%s/theory.html"><span class="dir">Следующая тема</span>%s</a>'
        % (next_t["slug"], html.escape(next_t["title"]))
        if next_t else ""
    )
    return '<nav class="pager">%s%s</nav>' % (left, right)


# --------------------------------------------------------------------------- #
#  Страницы
# --------------------------------------------------------------------------- #

SITE_URL = "https://krovan3.github.io/infa-site"


def build_search(data):
    """Индекс поиска по темам и страница поиска."""
    items = []
    for grade_dir in ("7-class", "8-class", "9-class", "10-class", "11-class"):
        grade = data[grade_dir]["classNum"]
        for chapter in data[grade_dir].get("chapters", []):
            for t in chapter["topics"]:
                heads = []
                src = CONTENT / grade_dir / t["slug"] / "theory.md"
                if src.exists():
                    for line in src.read_text(encoding="utf-8").splitlines():
                        if line.startswith("## "):
                            heads.append(re.sub(r"^##\s+", "", line).strip())
                items.append({
                    "g": grade,
                    "s": t["slug"],
                    "n": t["num"],
                    "t": t["title"],
                    "d": t["desc"],
                    "h": heads,
                })
    (ROOT / "search.json").write_text(
        json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8"
    )

    page = head("Поиск по темам — Информатика", "", "Поиск по темам и конспектам сайта.")
    page += (
        "<body>\n"
        '<div class="container">\n'
        '<a href="index.html" class="back">← На главную</a>\n'
        '<a href="index.html" class="back">← К классам</a>\n'
        "<h1>🔎 Поиск по сайту</h1>\n"
        '<p class="subtitle">Слово, тема или § — найдём конспект и практику</p>\n'
        '<label class="visually-hidden" for="q">Поисковый запрос</label>\n'
        '<input type="search" id="q" class="hw-input" placeholder="Например: цикл, кодирование, IP-адрес" autocomplete="off">\n'
        '<p class="muted" id="hint">Начните вводить запрос.</p>\n'
        '<div id="results" class="search-results"></div>\n'
        "</div>\n"
        '<script src="assets/search.js"></script>\n'
        "</body>\n</html>\n"
    )
    (ROOT / "search.html").write_text(page, encoding="utf-8")


def build_sitemap():
    urls = []
    for path in sorted(ROOT.rglob("*.html")):
        rel = path.relative_to(ROOT)
        if any(part.startswith(".") for part in rel.parts):
            continue
        if rel.parts and rel.parts[0] == "content":
            continue
        if rel.as_posix() == "404.html":
            continue
        href = SITE_URL + "/" + ("" if rel.as_posix() == "index.html" else rel.as_posix())
        urls.append("  <url><loc>%s</loc></url>" % href)

    body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(body, encoding="utf-8")


def build_home(data):
    site = data["site"]
    cards = []
    for grade_dir in ("7-class", "8-class", "9-class", "10-class", "11-class"):
        g = data[grade_dir]
        cards.append(
            '<a href="%s/index.html" class="card %s">\n'
            '  <div class="class-num">%s</div>\n'
            '  <div class="class-label">класс</div>\n'
            '  <div class="topics">%s</div>\n'
            "</a>" % (grade_dir, g["accent"], g["classNum"], g["cardTopics"])
        )

    trainers = []
    for t in data["trainers"]:
        trainers.append(
            '<a href="trainers/%s.html" class="card %s">\n'
            '  <div class="class-num">%s</div>\n'
            '  <div class="class-label">%s</div>\n'
            '  <div class="topics">%s</div>\n'
            "</a>" % (t["slug"], t["accent"], t["icon"], t["label"], t["desc"])
        )

    body = (
        '<body class="page-home">\n'
        "<header>\n"
        "  <h1>%s</h1>\n"
        '  <p class="subtitle">%s</p>\n'
        '  <p class="home-search"><a href="search.html">🔎 Поиск по темам</a></p>\n'
        "</header>\n"
        '<main class="classes">\n'
        "%s\n"
        "</main>\n"
        '<section class="trainers">\n'
        '  <div class="trainers-head">\n'
        "    <h2>🎮 Тренажёры</h2>\n"
        '    <p>Проверь себя в интерактивной форме</p>\n'
        "  </div>\n"
        '  <div class="trainer-grid" style="margin-top:24px">\n'
        "%s\n"
        "  </div>\n"
        "</section>\n"
        "<footer>© Информатика 7–11 · Базовый уровень · %s</footer>\n"
        "</body>\n</html>\n"
        % (site["title"], site["subtitle"], "\n".join(cards), "\n".join(trainers), site["author"])
    )
    page = head(site["title"] + " — 7–11 класс", "", "Школьный сайт по информатике: теория и практика для 7–11 классов.")
    (ROOT / "index.html").write_text(page + body, encoding="utf-8")


def build_grade(grade_dir, g):
    rows = []
    for chapter in g.get("chapters", []):
        topics_html = []
        for t in chapter["topics"]:
            topics_html.append(
                '<div class="topic">\n'
                '  <div class="topic-num">%s</div>\n'
                '  <div class="topic-info"><h3>%s</h3><p>%s</p></div>\n'
                '  <div class="topic-links">'
                '<a href="%s/theory.html">📖 Теория</a>'
                '<a href="%s/practice.html" class="practice-link">🎯 Практика</a>'
                "</div>\n"
                "</div>" % (t["num"], html.escape(t["title"]), html.escape(t["desc"]), t["slug"], t["slug"])
            )
        rows.append(
            '<div class="chapter">\n'
            '  <div class="chapter-title">%s</div>\n'
            '  <div class="topics">\n%s\n  </div>\n'
            "</div>" % (html.escape(chapter["title"]), "\n".join(topics_html))
        )

    if not rows:
        planned = g.get("cardTopics", "").replace("<br>", " · ")
        body_inner = (
            '<div class="soon-wrap">\n'
            '  <div class="soon-icon">🚧</div>\n'
            "  <p>Материалы для этого класса ещё готовятся. Совсем скоро здесь появятся конспекты и задания.</p>\n"
            "  <p class=\"muted\" style=\"margin-top:8px\">Планируется: %s</p>\n"
            '  <a href="../index.html" class="practice-btn secondary">На главную</a>\n'
            "</div>" % html.escape(planned)
        )
    else:
        body_inner = "\n".join(rows)

    page = head("%s — Информатика" % g["title"], "../", g.get("subtitle", "")) + (
        "<body>\n"
        '<div class="container">\n'
        '<a href="../index.html" class="back">← На главную</a>\n'
        "<h1>%s</h1>\n"
        '<p class="subtitle">%s</p>\n'
        '<p class="frp-link"><a href="../search.html">🔎 Поиск по темам</a></p>\n'
        "%s\n"
        "</div>\n"
        "</body>\n</html>\n" % (g["title"], html.escape(g.get("subtitle", "")), body_inner)
    )
    target = ROOT / grade_dir / "index.html"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(page, encoding="utf-8")


def build_frp(data):
    """Страница сверки содержания с федеральной рабочей программой."""
    frp_path = CONTENT / "frp.json"
    if not frp_path.exists():
        return
    frp = json.loads(frp_path.read_text(encoding="utf-8"))

    index = {}
    for grade_dir in ("7-class", "8-class", "9-class", "10-class", "11-class"):
        for chapter in data[grade_dir].get("chapters", []):
            for t in chapter["topics"]:
                index[t["slug"]] = (grade_dir, t["title"], t["num"])

    badge = {
        "ok": '<span class="frp-badge frp-ok">✓ покрыто</span>',
        "partial": '<span class="frp-badge frp-partial">≈ частично</span>',
        "added": '<span class="frp-badge frp-added">＋ добавлено</span>',
    }

    blocks = []
    for cls in frp["classes"]:
        blocks.append('<div class="theory-block">\n<h2>%s</h2>' % html.escape(cls["title"]))
        for sec in cls["sections"]:
            blocks.append('<div class="chapter-title">%s</div>' % html.escape(sec["title"]))
            blocks.append('<div class="table-wrap"><table>')
            blocks.append("<thead><tr><th>Содержание ФРП</th><th>Темы сайта</th><th>Статус</th></tr></thead><tbody>")
            for item in sec["items"]:
                links = []
                for slug in item.get("topics", []):
                    if slug in index:
                        g, title, num = index[slug]
                        links.append('<a href="%s/%s/theory.html">§ %s. %s</a>' % (g, slug, num, html.escape(title)))
                    else:
                        links.append('<span class="muted">%s</span>' % html.escape(slug))
                note = item.get("note")
                note_html = '<div class="frp-note">%s</div>' % html.escape(note) if note else ""
                blocks.append(
                    "<tr><td>%s</td><td>%s%s</td><td>%s</td></tr>"
                    % (
                        html.escape(item["frp"]),
                        "<br>".join(links) if links else '<span class="muted">—</span>',
                        note_html,
                        badge.get(item.get("status"), ""),
                    )
                )
            blocks.append("</tbody></table></div>")
        blocks.append("</div>")

    body = (
        '<a href="index.html" class="back">← На главную</a>\n'
        "<h1>Соответствие ФРП ООО</h1>\n"
        '<p class="subtitle">%s · сверено %s</p>\n'
        '<div class="theory-block">\n'
        "<h2>Как читать таблицу</h2>\n"
        "<p>Каждая строка — содержание обучения из федеральной рабочей программы. "
        "Во втором столбце — тема сайта, где это содержание раскрыто.</p>\n"
        '<p><span class="frp-badge frp-ok">✓ покрыто</span> — тема есть и соответствует программе. '
        '<span class="frp-badge frp-partial">≈ частично</span> — содержание раскрыто не полностью '
        'или подробно изучается в другом классе. '
        '<span class="frp-badge frp-added">＋ добавлено</span> — тема добавлена, чтобы закрыть требование ФРП.</p>\n'
        '<p class="muted">Источник: <a href="%s">%s</a>.</p>\n'
        "</div>\n%s\n" % (html.escape(frp["source"]), html.escape(frp["checkedAt"]),
                          frp["sourceUrl"], html.escape(frp["source"]), "\n".join(blocks))
    )

    page = head("Соответствие ФРП — Информатика", "", "Сверка содержания сайта с федеральной рабочей программой по информатике 7–9 классов.")
    page += "<body>\n" + body + "</body>\n</html>\n"
    (ROOT / "frp.html").write_text(page, encoding="utf-8")


GENERATORS = {"units", "binary", "graphics", "sound", "speed"}


def validate_quiz(quiz, where):
    """Проверяет банк вопросов и возвращает список замечаний."""
    problems = []
    for key in ("topic", "num"):
        if not isinstance(quiz.get(key), str) or not quiz.get(key):
            problems.append("нет поля %s" % key)
    if not isinstance(quiz.get("time"), int) or not (1 <= quiz["time"] <= 90):
        problems.append("time должно быть целым числом минут (1–90)")
    gen = quiz.get("generator")
    if gen is not None and gen not in GENERATORS:
        problems.append("неизвестный генератор: %s" % gen)

    manual = quiz.get("manual")
    if not isinstance(manual, list):
        problems.append("manual должен быть списком")
        manual = []

    for idx, q in enumerate(manual, 1):
        prefix = "вопрос %d" % idx
        if not isinstance(q.get("q"), str) or len(q.get("q", "")) < 5:
            problems.append("%s: пустой текст" % prefix)
        kind = q.get("type")
        if kind == "choice":
            opts = q.get("options")
            if not isinstance(opts, list) or len(opts) < 2:
                problems.append("%s: нужны минимум 2 варианта" % prefix)
            elif not isinstance(q.get("answer"), int) or not (0 <= q["answer"] < len(opts)):
                problems.append("%s: answer должен быть номером верного варианта" % prefix)
        elif kind == "number":
            if not isinstance(q.get("answer"), (int, float)):
                problems.append("%s: answer должен быть числом" % prefix)
        elif kind == "text":
            ans = q.get("answer")
            if not (isinstance(ans, str) and ans.strip()) and not (
                isinstance(ans, list) and ans and all(isinstance(a, str) and a.strip() for a in ans)
            ):
                problems.append("%s: answer должен быть строкой или списком строк" % prefix)
        else:
            problems.append("%s: неизвестный тип %r" % (prefix, kind))

    # каждому ученику достаётся случайная восьмёрка из банка,
    # поэтому в банке должно быть заметно больше вопросов, чем показывается
    need = 20
    if len(manual) < need:
        problems.append("вопросов %d, нужно минимум %d" % (len(manual), need))

    if problems:
        print("  ! %s: %s" % (where, "; ".join(problems)))
    return problems


def bank_page(title, num, grade_num, desc, quiz):
    """Отдельная страница «Банк заданий» для тем с ручной страницей практики."""
    count = len(quiz.get("manual", []))
    page = head("Банк заданий: %s — %s класс" % (title, grade_num), "../../", desc)
    page += "<body>\n"
    page += '<div class="container">\n'
    page += '<a href="practice.html" class="back">← К странице практики</a>\n'
    page += '<a href="../index.html" class="back">← К темам %s класса</a>\n' % grade_num
    page += "<h1>%s</h1>\n" % html.escape(title)
    page += '<p class="subtitle">§ %s · %s класс · банк заданий: %d вопросов</p>\n' % (num, grade_num, count)
    page += '<section class="hw-bank" id="hw-bank"></section>\n'
    page += "</div>\n"
    quiz_json = json.dumps(quiz, ensure_ascii=False).replace("</", "<\\/")
    page += '<script id="hw-quiz" type="application/json">%s</script>\n' % quiz_json
    page += '<script src="../../assets/bank.js"></script>\n'
    page += "</body>\n</html>\n"
    return page


def add_bank_link(html_text, count):
    """Вставляет кнопку-ссылку на банк перед </body> ручной страницы."""
    link = (
        '<div style="max-width:900px;width:100%;margin:0 auto;padding:0 24px 24px;box-sizing:border-box">'
        '<a href="bank.html" style="display:block;text-align:center;background:#38bdf8;color:#0f172a;'
        'text-decoration:none;padding:14px 24px;border-radius:12px;font-weight:700;'
        'font-family:Segoe UI,Tahoma,sans-serif">📝 Банк заданий: ' + str(count) + ' вопросов →</a></div>\n'
    )
    idx = html_text.rfind("</body>")
    if idx == -1:
        return html_text + link
    return html_text[:idx] + link + html_text[idx:]


def build_lessons(grade_dir, g):
    flat = []
    for chapter in g.get("chapters", []):
        flat.extend(chapter["topics"])

    stub_body = (
        '<div class="theory-block">\n'
        "<h2>🚧 Материал готовится</h2>\n"
        "<p>Конспект и задания по этой теме ещё пишутся. Загляните позже — "
        "страница появится автоматически.</p>\n"
        '<p><a href="../index.html">← Вернуться к списку тем</a></p>\n'
        "</div>\n"
    )

    missing = []
    for idx, t in enumerate(flat):
        slug = t["slug"]
        topic_dir = ROOT / grade_dir / slug
        (topic_dir).mkdir(parents=True, exist_ok=True)

        src_dir = CONTENT / grade_dir / slug
        prev_t = flat[idx - 1] if idx > 0 else None
        next_t = flat[idx + 1] if idx + 1 < len(flat) else None

        theory_src = src_dir / "theory.md"
        practice_src = src_dir / "practice.md"
        theory_manual = src_dir / "theory.html"
        practice_manual = src_dir / "practice.html"

        if theory_manual.exists():
            # ручная страница важнее собранной из Markdown
            shutil.copyfile(str(theory_manual), str(topic_dir / "theory.html"))
        elif theory_src.exists():
            body = render_md(theory_src.read_text(encoding="utf-8"))
            (topic_dir / "theory.html").write_text(
                lesson_page(t["title"], t["num"], g["classNum"], t["desc"], body, "../../", "theory"),
                encoding="utf-8",
            )
        else:
            missing.append(str(theory_src.relative_to(ROOT)))
            (topic_dir / "theory.html").write_text(
                lesson_page(t["title"], t["num"], g["classNum"], t["desc"], stub_body, "../../", "theory"),
                encoding="utf-8",
            )

        quiz = None
        quiz_path = CONTENT / "quizzes" / grade_dir / (slug + ".json")
        if quiz_path.exists():
            try:
                quiz = json.loads(quiz_path.read_text(encoding="utf-8"))
                validate_quiz(quiz, str(quiz_path.relative_to(ROOT)))
            except ValueError as exc:
                print("  ! %s: %s" % (quiz_path.relative_to(ROOT), exc))
                quiz = None

        if practice_manual.exists():
            # ручная страница: копируем как есть, но если есть банк — добавляем ссылку на него
            manual_html = practice_manual.read_text(encoding="utf-8")
            if quiz:
                manual_html = add_bank_link(manual_html, len(quiz.get("manual", [])))
                (topic_dir / "bank.html").write_text(
                    bank_page(t["title"], t["num"], g["classNum"], t["desc"], quiz),
                    encoding="utf-8",
                )
            (topic_dir / "practice.html").write_text(manual_html, encoding="utf-8")
        elif practice_src.exists():
            body = render_md(practice_src.read_text(encoding="utf-8"))
            (topic_dir / "practice.html").write_text(
                lesson_page(t["title"], t["num"], g["classNum"], t["desc"], body, "../../", "practice",
                            pager_html(prev_t, next_t), quiz),
                encoding="utf-8",
            )
        else:
            missing.append(str(practice_src.relative_to(ROOT)))
            (topic_dir / "practice.html").write_text(
                lesson_page(t["title"], t["num"], g["classNum"], t["desc"], stub_body, "../../", "practice",
                            pager_html(prev_t, next_t)),
                encoding="utf-8",
            )

    return missing


def check_links():
    problems = []
    for path in sorted(ROOT.rglob("*.html")):
        rel = path.relative_to(ROOT)
        if any(part.startswith(".") for part in rel.parts):
            continue
        # исходники в content/ лежат «не на своих» местах — их не проверяем
        if rel.parts and rel.parts[0] == "content":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        # примеры кода не содержат настоящих ссылок — не проверяем их
        text = re.sub(r"<pre\b[\s\S]*?</pre>", " ", text)
        text = re.sub(r"<code\b[\s\S]*?</code>", " ", text)
        for m in re.finditer(r'(?:href|src)="([^"]+)"', text):
            target = m.group(1)
            if target.startswith(("http://", "https://", "mailto:", "data:", "#", "tel:")):
                continue
            # абсолютные пути от корня сайта (страница 404) проверять локально нельзя
            if target.startswith("/"):
                continue
            clean = target.split("#")[0].split("?")[0]
            if not clean:
                continue
            resolved = (path.parent / clean).resolve()
            if not resolved.exists():
                problems.append("%s -> %s" % (rel.as_posix(), target))
    return problems


def main():
    data = json.loads((CONTENT / "topics.json").read_text(encoding="utf-8"))

    build_home(data)
    print("  index.html")

    build_search(data)
    print("  search.html")

    build_frp(data)
    print("  frp.html")

    for grade_dir in ("7-class", "8-class", "9-class", "10-class", "11-class"):
        g = data[grade_dir]
        build_grade(grade_dir, g)
        print("  %s/index.html" % grade_dir)

    missing = []
    for grade_dir in ("7-class", "8-class", "9-class", "10-class", "11-class"):
        missing.extend(build_lessons(grade_dir, data[grade_dir]))

    total = len(list(ROOT.rglob("*.html")))
    build_sitemap()
    print("  sitemap.xml")
    print("\nГотово: %d HTML-страниц" % total)

    if missing:
        print("Нет исходников (%d):" % len(missing))
        for m in missing:
            print("  -", m)

    if "--check" in sys.argv:
        problems = check_links()
        if problems:
            print("\nБитые ссылки (%d):" % len(problems))
            for p in problems:
                print("  -", p)
            return 1
        print("\nСсылки в порядке.")


if __name__ == "__main__":
    sys.exit(main() or 0)
