# Component snippets

Copy these. All classes are already styled in `assets/style.css`. Wrap English
or other LTR terms inside an Arabic page with `<span class="en">…</span>` so
the bidi algorithm doesn't scramble them.

## Zone (one chapter)
```html
<div class="zone" id="s1">
<h2 class="chapter-title">🧼 Chapter title <span class="pg">p2–5</span></h2>
<h2>🧼 Section heading</h2>
<h3>Sub-heading</h3>
...
</div><!-- /zone s1 -->
```
The `<!-- /zone sN -->` comment is required: the build script uses it to
apply colour themes.

## Boxes
```html
<div class="def-box"><b>Term:</b> definition.</div>           <!-- dashed: definitions -->
<div class="plain-box"><b>🗣️ In plain words:</b> ...</div>    <!-- simplification in the student's own dialect -->
<div class="note-box"><b>🧠 Memory hook:</b> ...</div>        <!-- yellow: hooks, warnings, source notes -->
<div class="link-box"><b>🔗 Connect:</b> ...</div>            <!-- blue: ties ideas together -->
<div class="answer-box"><b>Activity:</b> ...</div>            <!-- green: model answers -->
```

## Pills (short parallel items)
```html
<div class="pillbar"><span class="pill">💞 item</span><span class="pill">…</span></div>
```

## Numbered badge list (ordered/explained points; `cols2` = two columns on desktop)
```html
<ol class="badge-list cols2"><li><b>Key</b>: explanation</li></ol>
```

## Cards (2-column grid of parallel concepts)
```html
<div class="cards"><div class="card"><h4>Title</h4>text</div>…</div>
```

## Person card (thinker / director / theorist; works inside `.cards`)
```html
<div class="person"><h4>Name</h4><div class="role">role, years</div>what to remember</div>
```

## Versus (exactly two sides)
```html
<div class="vs"><div class="a"><h4>A</h4>…</div><div class="b"><h4>B</h4>…</div></div>
```

## Tables (comparison, lists of works, quick reference)
```html
<table><tr><th>Col</th><th>Col</th></tr><tr><td><b>Row</b></td><td>…</td></tr></table>
```
Long tables: split by theme into several short tables rather than one 22-row
table; each gets an `<h3>`.

## Flow (process, cause → effect)
```html
<div class="flow"><span class="step">A</span><span class="arrow">←</span><span class="step">B</span></div>
```
In RTL the arrow `←` points in reading direction; in LTR use `→`.

## Timeline (history, sequence of events)
```html
<div class="timeline"><div class="tl-item"><span class="yr">1954</span> event</div></div>
```

## Quick-reference table + solved MCQs (end of document)
```html
<div class="quick-ref"><table>…</table></div>
<div class="mcq-grid">
 <div class="mcq"><div class="q">1. Question?</div><div class="opts">
  <div class="opt">A) …</div><div class="opt correct">B) right answer</div>
  <div class="opt">C) …</div><div class="opt">D) …</div></div></div>
</div>
```
Vary the position of `correct` across questions.

## Choosing blocks by content
| The source has… | Use |
|---|---|
| definitions, terms | def-box (+ plain-box restating it) |
| a person's contribution / theory | person card |
| two things contrasted | `vs` for 2 short items, table for 3+ attributes |
| steps, causes, stages | flow or badge-list |
| dates / history | timeline |
| lists of types, features | pillbar (short) or badge-list (explained) |
| examples, case studies | card or note-box |
| formulas / procedures | def-box, steps in badge-list |
| exam questions in the source | answer-box / solved mcq, keep source wording |
