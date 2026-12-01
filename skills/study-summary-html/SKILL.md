---
name: study-summary-html
description: Turn any study material (PDF, scanned PDF, Word, PowerPoint, images, lecture notes, several files at once) into one styled, self-contained HTML study summary that is easier to understand and revise from, with colour-coded chapters, definition boxes, comparison tables, timelines, memory hooks and solved MCQs, ready to print to PDF. Works for any subject and any language (Arabic RTL by default, with colloquial Egyptian explanations, or LTR languages). Use this whenever the user uploads or points to course material, a module, lecture, chapter, course reader (مذكرة / موديول / محاضرة) and asks to summarize, simplify, "make it easier to study", "ملخص", "لخص", "اعمل زي الملخص اللي فات", or wants a study guide, revision sheet or exam prep from documents, even if they never say "HTML" or name this skill.
---

# Study summary (HTML)

Goal: the student opens one file and can understand and revise the whole
material without going back to the source. The summary should read like a
good tutor re-explained the source, not like a shortened copy.

## Workflow

1. **Inventory the inputs.** List every file the user gave (any number, any
   format). Note page counts. If the user gave several files, ask only if it is
   unclear whether they want one merged summary or one per file; default to one
   summary per file when they are different subjects/courses, one merged
   summary when they are parts of the same course.
2. **Read everything before writing.** PDFs are read in chunks (the Read tool
   caps at 20 pages; use 12–15 so images stay legible). Never summarize from
   the first pages and guess the rest. For scans/photos read them visually; for
   DOCX/PPTX extract text first (see the docx/pptx/pdf skills if available).
   The point: the student will trust this file instead of the source, so a
   skipped section is a silent hole in their exam prep.
3. **Pick the detail level.** Default is *moderately condensed*: roughly one
   screen of summary per 1–1.5 source pages for dense text. If the user says
   "less condensed / don't shorten too much" give more detail (keep examples,
   names, dates, sub-points); if they say "shorter", compress to key
   definitions + tables. When the user compares to a previous summary
   ("10% less compressed than last time"), adjust relative to that.
4. **Keep the source order.** Follow the source's sequence of topics so the
   student can flip between summary and source. Surface-level reorganising
   (a "map" and timeline at the start, a quick-reference table and quiz at
   the end) is fine and helpful; reshuffling the middle is not. Mark each
   chapter with its source pages (`<span class="pg">p9–17</span>`).
5. **Choose building blocks for this subject** (see
   `references/components.md`, section "Choosing blocks by content"). Look at
   what the material is made of: history → timeline; thinkers/directors →
   person cards; contrasts → vs/tables; processes → flow; terminology →
   glossary cards; theory with examples → card per example. Do not force a
   component the content doesn't call for.
6. **Write the zones** (chapters) as HTML parts in a scratch folder, then
   build with `scripts/build_summary.py`. Write long documents in several part
   files (one per 2–3 chapters) rather than one giant file.
7. **Build and verify.**
   ```bash
   python <skill-dir>/scripts/build_summary.py --title "..." --heading "..." \
     --subtitle "..." --lang ar --parts p1.html p2.html --out summary.html --check
   ```
   It checks balanced markup and phone-width overflow. Then look at a couple
   of screenshots (Playwright is preinstalled in cloud sessions) before
   claiming it looks right; say honestly which parts you did and did not
   view.
8. **Deliver.** Save in the user's project/working directory (not only a temp
   folder) and send the file. Report: what's inside, which source oddities you
   found, what you did not verify. Commit/push only if the session's git
   instructions say to.

## Faithfulness rules (why they matter: this is exam material)

- **Do not invent facts.** Every claim must trace to the source. Your own
  additions are allowed only as clearly separate learning aids: memory hooks,
  "in plain words" restatements, the timeline/quick-reference, quiz questions.
- **Label your own material.** MCQs you write are "from the summary, not the
  instructor" (the source may have none). Mnemonics you invent are fine but
  don't present them as the author's wording.
- **Flag, don't silently fix, source problems.** Garbled scan/OCR text,
  contradictory dates, duplicated passages, references to missing chapters.
  Put a short `note-box` ("📌 note on the file: …"). If you are *sure* a date or
  name is wrong in the source, show both ("1952 in the file; actual film date
  1962"). If unsure, say the source is unclear rather than guessing.
- **Merge duplicates but say so** (e.g. "this list repeats on p23; not
  repeated here").
- Keep names, terms, numbers, quotations exactly; keep technical terms in the
  original language next to the translation (`<span class="en">Catharsis</span>`).
- Don't drop exam-relevant requirements stated in the source (assignment
  rules, page limits, lists of required films/readings): they belong in the
  summary.

## Language and tone

- Match the user's language. For Arabic students default to **RTL page with
  formal terms kept and an Egyptian-colloquial "بالبلدي" restatement** after
  hard definitions (this is the style the user approved). Ask once if the
  dialect is unclear. For English/French etc. use `--lang en` (LTR) and plain
  clear language instead of the dialect box.
- Explain the *why*, not just the *what*: a one-line "memory hook" or
  "connect the idea" box at the end of each major section.
- Emoji in headings are part of the style (they make scanning easier); keep
  them one per heading.

## Structure of a good summary

1. Title block + auto TOC (built by the script).
2. **Map zone** (optional but recommended for long material): a flow of the
   big ideas + a timeline if the content has dates.
3. One zone per chapter/topic in source order. Inside: `h2` sections →
   definitions → explanation → table/list → example → memory hook.
4. **Final zone**: quick-reference table (concept / short idea / name),
   16–20 solved MCQs covering every zone, one "connect the big idea" box.

Colour themes alternate automatically per zone; nothing to configure.

## Output rules

- One self-contained `.html` file; fonts load from Google Fonts but the page
  must work if they fail. No external JS.
- Print-to-PDF works: pagination CSS keeps boxes and headings together.
- Must not scroll horizontally at 390px width (the build script checks).

## Word (.docx) version

If the student wants to edit the summary in Word, convert the finished page:
`python <skill-dir>/scripts/html_to_docx.py summary.html summary.docx`
(needs python-docx and beautifulsoup4). It rebuilds headings, boxes, tables,
timelines and quizzes as real Word elements (RTL aware), so everything stays
editable. Default font is Arial, which has Arabic glyphs in Word; a machine
without Arabic-capable fonts shows empty squares, so check with `--font` if
you preview it in LibreOffice.

## Reference files

- `references/components.md` — copy-paste snippets for every block and a table
  for choosing blocks by content type. Read it before writing the first zone.
- `assets/style.css` — the stylesheet inlined by the script (RTL + LTR, print).
- `scripts/build_summary.py` — assembles parts, builds the TOC, validates.
- `scripts/html_to_docx.py` — editable Word export of a finished summary.
