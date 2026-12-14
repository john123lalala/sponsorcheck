"""Fill the CS 441 final-project slide template for the SponsorCheck video (no demo, <= 5 min).

Usage: python build_slides.py <template.pptx> <out.pptx>
"""
import copy
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

NAVY, ORANGE, BLUE = RGBColor(0x13, 0x29, 0x4B), RGBColor(0xE8, 0x4A, 0x27), RGBColor(0x1D, 0x58, 0xA7)
GREY, PANEL, WHITE, INK = RGBColor(0x5F, 0x63, 0x6B), RGBColor(0xEE, 0xF1, 0xF6), RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0x1F, 0x23, 0x2B)
FONT = "Arial"

src, dst = sys.argv[1], sys.argv[2]
prs = Presentation(src)
S = list(prs.slides)

# ---------------------------------------------------------------- remove the demo slides (12-15)
sldIdLst = prs.slides._sldIdLst
for sldId in list(sldIdLst)[11:15]:
    prs.part.drop_rel(sldId.rId)
    sldIdLst.remove(sldId)


# ---------------------------------------------------------------- helpers
def ph(slide, idx):
    return next(s for s in slide.placeholders if s.placeholder_format.idx == idx)


def set_runs(par, text, size=None, bold=None, color=None):
    """Replace a paragraph's text, keeping the first run's formatting."""
    runs = par.runs
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            r._r.getparent().remove(r._r)
        r = runs[0]
    else:
        r = par.add_run(); r.text = text
    if size: r.font.size = Pt(size)
    if bold is not None: r.font.bold = bold
    if color is not None: r.font.color.rgb = color
    return r


def set_title(slide, text):
    tf = ph(slide, 0).text_frame
    set_runs(tf.paragraphs[0], text)
    for p in tf.paragraphs[1:]:
        p._p.getparent().remove(p._p)


def set_bullets(shape, items, size=None):
    """items: list of (level, text). Re-uses the placeholder's own paragraph formatting."""
    tf = shape.text_frame
    paras = tf.paragraphs
    proto = {0: paras[0]._p}
    for p in paras:
        proto.setdefault(p.level, p._p)
    body = paras[0]._p.getparent()
    for p in paras:
        body.remove(p._p)
    for level, text in items:
        el = copy.deepcopy(proto.get(level, proto[0]))
        body.append(el)
    for (level, text), p in zip(items, tf.paragraphs):
        p.level = level
        set_runs(p, text, size=size)
        if p.runs and "**" in text:
            pass


def box(slide, x, y, w, h, fill=PANEL, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.shadow.inherit = False
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid(); s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line; s.line.width = Pt(1.25)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.text_frame.text = ""
    return s


def text(slide, x, y, w, h, lines, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         spacing=4, name=None):
    """lines: list of str or list of (text, {size,bold,color,italic}) runs per line."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name: tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = anchor
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(spacing)
        runs = line if isinstance(line, list) else [(line, {})]
        for t, o in runs:
            r = p.add_run(); r.text = t
            f = r.font; f.name = FONT
            f.size = Pt(o.get("size", size)); f.bold = o.get("bold", bold); f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
    return tb


def chip(slide, x, y, label, fill):
    b = box(slide, x, y, 1.55, 0.34, fill=fill, radius=0.5)
    tf = b.text_frame; tf.margin_top = tf.margin_bottom = Inches(0)
    p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
    r = p.add_run(); r.text = label; r.font.size = Pt(11); r.font.bold = True; r.font.color.rgb = WHITE; r.font.name = FONT
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE


def arrow(slide, x, y, w=0.45, h=0.36):
    a = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    a.fill.solid(); a.fill.fore_color.rgb = ORANGE; a.line.fill.background(); a.shadow.inherit = False


def notes(slide, script):
    slide.notes_slide.notes_text_frame.text = script


def divider(slide, title, tagline):
    tf = ph(slide, 0).text_frame
    set_runs(tf.paragraphs[0], title)
    last = [p for p in tf.paragraphs if p.runs][-1]
    set_runs(last, tagline)


# ---------------------------------------------------------------- 1. title
s = S[0]
t = ph(s, 0).text_frame
set_runs(t.paragraphs[0], "SponsorCheck", size=66)
sub = ph(s, 1).text_frame
set_runs(sub.paragraphs[0], "Does this job posting exclude candidates who need visa sponsorship?", size=20)
for p in sub.paragraphs[1:]:
    p._p.getparent().remove(p._p)
p2 = sub.add_paragraph(); r = p2.add_run(); r.text = "Xin Zhang (xinz13)  ·  CS 441, Fall 2026"; r.font.size = Pt(16)
r.font.color.rgb = WHITE

# ---------------------------------------------------------------- 2. divider
divider(S[1], "Problem Definition", "Why international students need this")

# ---------------------------------------------------------------- 3. problem
s = S[2]
set_title(s, "Problem: can I even apply to this job?")
body = ph(s, 1)
body.left, body.top, body.width, body.height = Inches(0.41), Inches(1.75), Inches(6.2), Inches(4.7)
set_bullets(body, [
    (0, "Every U.S. posting hides one sentence about work authorization, often written indirectly"),
    (0, "International (F-1) students check dozens of postings a day during recruiting season"),
    (0, "Misreading it wastes an application, or makes students skip jobs that would accept them"),
    (0, "Goal: read a posting and predict whether it excludes people who need sponsorship"),
    (1, "Wrongly hiding an open job costs a real opportunity, so precision on \"excluded\" matters most"),
], size=17)
quotes = [
    ("\"We are unable to sponsor visas for this role.\"", "Excluded", ORANGE),
    ("\"Applicant must be a U.S. person (ITAR).\"", "Excluded", ORANGE),
    ("\"Ability to obtain a SECRET clearance.\"", "Excluded", ORANGE),
    ("\"We do not discriminate on the basis of … citizenship status.\"", "Not excluded", BLUE),
]
y = 1.85
for q, lab, col in quotes:
    box(s, 7.05, y, 5.85, 0.95)
    text(s, 7.25, y + 0.07, 3.9, 0.8, [q], size=15, anchor=MSO_ANCHOR.MIDDLE)
    chip(s, 11.2, y + 0.3, lab, col)
    y += 1.07
text(s, 7.05, y - 0.04, 5.85, 0.35, ["Real sentences from postings; the last one is a look-alike."], size=12, color=GREY)

# ---------------------------------------------------------------- 4. divider
divider(S[3], "2. Approach", "Extract the right sentences, then classify")

# ---------------------------------------------------------------- 5. pipeline
s = S[4]
set_title(s, "Machine learning pipeline")
ph(s, 1)._element.getparent().remove(ph(s, 1)._element)
steps = [
    ("Job posting", "Text: title + full description (median ≈ 4,600 characters)"),
    ("Sentence extraction", "Keep the title + sentences that mention sponsor, visa, citizen, U.S. person, ITAR, export control, clearance, authorized to work, CPT/OPT"),
    ("Classifier", "Keyword rule\nTF-IDF + logistic regression\nFine-tuned DistilBERT"),
    ("Output", "P(excluded) ∈ [0, 1] → label 1 / 0, plus the sentence it is based on"),
]
x, w = 0.45, 2.75
for i, (head, desc) in enumerate(steps):
    b = box(s, x, 1.85, w, 2.25, fill=NAVY if i in (1, 2) else PANEL)
    col = WHITE if i in (1, 2) else INK
    text(s, x + 0.15, 1.97, w - 0.3, 0.45, [head], size=17, bold=True, color=ORANGE if i in (1, 2) else NAVY)
    text(s, x + 0.15, 2.45, w - 0.3, 1.6, desc.split("\n"), size=14, color=col, spacing=3)
    if i < 3:
        arrow(s, x + w + 0.07, 2.8)
    x += w + 0.6
# real examples
text(s, 0.45, 4.35, 12.4, 0.4, ["Two real test postings, as the models see them"], size=14, bold=True, color=NAVY)
ex = [
    ("Self Financial | Data Scientist || We can only consider candidates who are US citizens or permanent residents (green "
     "card holders). || We are unable to offer visa sponsorship of any kind, now or in the future.", "excluded  (p = 0.999)", ORANGE),
    ("Lila Sciences | Co-Op, Bayesian Methods || Lila Sciences is committed to equal employment opportunity regardless of "
     "race, color, … citizenship, marital status, …", "not excluded  (p = 0.000)", BLUE),
]
y = 4.8
for inp, out, col in ex:
    box(s, 0.45, y, 9.6, 0.78)
    text(s, 0.6, y + 0.05, 9.3, 0.7, [inp], size=12.5, anchor=MSO_ANCHOR.MIDDLE)
    arrow(s, 10.17, y + 0.22, w=0.38, h=0.32)
    text(s, 10.6, y + 0.05, 2.35, 0.7, [out], size=13, bold=True, color=col, anchor=MSO_ANCHOR.MIDDLE)
    y += 0.9

# ---------------------------------------------------------------- 6. proposed solution
s = S[5]
set_title(s, "Three models on the same input")
ph(s, 1)._element.getparent().remove(ph(s, 1)._element)
cards = [
    ("Keyword rule", "reference, no learning",
     ["Hand-written regular expressions: \"unable to sponsor\", \"U.S. citizen\", \"U.S. person\", \"obtain … clearance\"",
      "Skips equal-opportunity sentences",
      "No training, no hyperparameters; written before the test set was labeled"]),
    ("TF-IDF + logistic regression", "baseline",
     ["Word 1–2-gram TF-IDF features, L2-regularized logistic regression",
      "Grid on validation: C ∈ {0.1, 1, 10} × n-grams × class weighting (12 settings)",
      "Selected: C = 10, 1–2-grams, balanced"]),
    ("Fine-tuned DistilBERT", "proposed",
     ["66M-parameter distilled BERT, classification head on [CLS], fine-tuned end to end",
      "Search on validation: learning rate {2e-5, 5e-5} × class weighting, 3 seeds each, up to 8 epochs",
      "Selected: lr 5e-5, no weighting; average of 3 seeds"]),
]
x = 0.45
for i, (name, role, pts) in enumerate(cards):
    box(s, x, 1.8, 4.0, 3.75, fill=NAVY if i == 2 else PANEL)
    col = WHITE if i == 2 else INK
    text(s, x + 0.2, 1.95, 3.6, 0.45, [name], size=18, bold=True, color=ORANGE if i == 2 else NAVY)
    text(s, x + 0.2, 2.4, 3.6, 0.35, [role.upper()], size=11, bold=True, color=RGBColor(0xC8, 0xD3, 0xE6) if i == 2 else GREY)
    text(s, x + 0.2, 2.85, 3.6, 2.6, ["•  " + p for p in pts], size=15, color=col, spacing=8)
    x += 4.22
text(s, 0.45, 5.75, 12.4, 0.75,
     [[("Why DistilBERT: ", {"bold": True, "color": NAVY}),
       ("context should separate look-alikes that a bag of words cannot (\"we do sponsor\" vs. \"we do not sponsor\"), "
        "and transfer learning needs little labeled data. All choices were made on validation; the test set was used once.", {})]],
     size=14)

# ---------------------------------------------------------------- 7. data
s = S[6]
set_title(s, "Data collection and curation")
ph(s, 1)._element.getparent().remove(ph(s, 1)._element)
cols = [
    ("Training + validation", "1,386", "postings from 680 companies", [
        "URLs from the SimplifyJobs internship and new-grad lists",
        "Full text from public job-board APIs (Greenhouse, Lever, Ashby, SmartRecruiters)",
        "797 with no work-authorization sentence → 0; the other 589 (358 distinct statements) labeled with LLM help from a written guideline",
        "300 excluded; split by company: 1,200 train / 186 validation",
    ]),
    ("Test set (designed by me)", "201", "hand-labeled postings from 42 companies", [
        "47 companies chosen across 6 sectors: defense/aerospace, chips, software, AI, finance, health/retail",
        "Up to 5 U.S. postings per company from their own career boards",
        "I labeled every posting from the full text: 75 excluded, 42 flagged hard cases",
        "No company overlap with training; 5 labels fixed in a consistency audit",
    ]),
]
x = 0.45
for i, (head, big, small, pts) in enumerate(cols):
    box(s, x, 1.8, 6.1, 4.75, fill=PANEL)
    text(s, x + 0.25, 1.92, 5.6, 0.45, [head], size=18, bold=True, color=NAVY)
    text(s, x + 0.25, 2.35, 2.1, 0.9, [big], size=44, bold=True, color=ORANGE)
    text(s, x + 2.35, 2.62, 3.5, 0.6, [small], size=14, color=GREY, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.25, 3.35, 5.6, 3.1, ["•  " + p for p in pts], size=15, spacing=8)
    x += 6.3

# ---------------------------------------------------------------- 8. divider
divider(S[7], "3. Results", "Best on validation is not best on new companies")

# ---------------------------------------------------------------- 9. results
s = S[8]
set_title(s, "Results on unseen companies")
ph(s, 1)._element.getparent().remove(ph(s, 1)._element)
text(s, 0.45, 1.75, 5.2, 0.7, [[("Metric: ", {"bold": True, "color": NAVY}),
                               ("precision, recall and F1 on the \"excluded\" class (F1 main; precision matters most)", {})]], size=13.5)
rows = [("Model", "Val F1", "Test F1"), ("Keyword rule", "0.915", "0.933"), ("TF-IDF + LR", "0.893", "0.923"),
        ("DistilBERT", "0.990", "0.847")]
tbl = s.shapes.add_table(4, 3, Inches(0.45), Inches(2.55), Inches(5.2), Inches(2.0)).table
for j, wdt in enumerate((2.4, 1.4, 1.4)):
    tbl.columns[j].width = Inches(wdt)
for i, row in enumerate(rows):
    for j, v in enumerate(row):
        c = tbl.cell(i, j); c.text = v
        p = c.text_frame.paragraphs[0]; r = p.runs[0]
        r.font.size = Pt(16); r.font.name = FONT; r.font.bold = i == 0 or (i == 3 and j > 0)
        r.font.color.rgb = WHITE if i == 0 else (ORANGE if i == 3 and j > 0 else INK)
        p.alignment = PP_ALIGN.LEFT if j == 0 else PP_ALIGN.CENTER
        c.fill.solid(); c.fill.fore_color.rgb = NAVY if i == 0 else (PANEL if i % 2 else WHITE)
text(s, 0.45, 4.75, 5.2, 1.6, [
    "Validation = same listing source as training; test = 42 new companies I chose.",
    "DistilBERT: best on validation, worst on the test set (recall 0.77).",
], size=15, color=INK, spacing=8)
s.shapes.add_picture("figures/fig1_test_scores.png", Inches(5.95), Inches(1.8), width=Inches(7.0))

# ---------------------------------------------------------------- 10. analysis
s = S[9]
set_title(s, "Analysis: a learned shortcut")
ph(s, 1)._element.getparent().remove(ph(s, 1)._element)
box(s, 0.45, 1.8, 6.6, 2.75, fill=PANEL)
text(s, 0.65, 1.92, 6.2, 0.4, ["Failure case (Varda Space, true label: excluded)"], size=14, bold=True, color=NAVY)
text(s, 0.65, 2.35, 6.2, 1.25, ["\"… our policy is to only hire 'US persons' who are permitted to have access to our technology "
                                "without an export license.\""], size=14.5, color=INK)
text(s, 0.65, 3.6, 6.2, 0.9, [[("DistilBERT: p = 0.001", {"bold": True, "color": ORANGE}),
                               ("   ·   TF-IDF and keyword rule: excluded", {"color": GREY})]], size=14)
text(s, 0.45, 4.75, 6.6, 1.8, [
    [("A shortcut in the training labels: ", {"bold": True, "color": NAVY}),
     ("14 of 18 training postings that mention an \"export license\" are labeled 0 (the company may apply for one, or "
      "\"may\" decline). In the test set the phrase means the opposite, and DistilBERT scored all 11 such exclusions "
      "below 0.5.", {})],
], size=14.5)
stats = [("5 → 0", "false positives on the 42 hard cases: keyword rule vs. both learned models (look-alikes)"),
         ("0 / 4", "\"authorized to work on an ongoing basis\" exclusions found by any model"),
         ("0.923 → 0.769", "TF-IDF test F1 when it reads the full posting instead of the extracted sentences")]
y = 1.8
for big, small in stats:
    box(s, 7.35, y, 5.55, 1.45, fill=WHITE, line=RGBColor(0xC9, 0xD1, 0xDD))
    text(s, 7.5, y + 0.12, 2.75, 1.2, [big], size=24, bold=True, color=ORANGE, anchor=MSO_ANCHOR.MIDDLE)
    text(s, 10.25, y + 0.12, 2.55, 1.2, [small], size=13, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    y += 1.6

# ---------------------------------------------------------------- 11. conclusion
s = S[10]
set_title(s, "Conclusion and takeaways")
ph(s, 1)._element.getparent().remove(ph(s, 1)._element)
blocks = [
    ("What I learned", [
        "Representation beat model size: extracting the right sentences mattered most",
        "The bigger model fit label shortcuts; a validation set from the same source hid it",
        "Learned models avoid look-alike false positives; rules catch exact phrasings",
    ]),
    ("Next steps", [
        "Build validation like the test set: new companies, new sectors",
        "Sentence-level labels and more varied exclusion wording in training",
        "Combine rule + model and show the evidence sentence in a browser extension",
    ]),
    ("What made it hard", [
        "Labels are judgment calls: export licenses, nationality-specific rules, \"may require\"",
        "Postings change daily, and many companies use boards without a public API",
    ]),
]
x = 0.45
for head, pts in blocks:
    box(s, x, 1.8, 4.0, 4.55, fill=PANEL)
    text(s, x + 0.2, 1.95, 3.6, 0.45, [head], size=18, bold=True, color=NAVY)
    text(s, x + 0.2, 2.5, 3.6, 3.8, ["•  " + p for p in pts], size=16, spacing=10)
    x += 4.22

# ---------------------------------------------------------------- 12. thank you
s = S[15]
tf = ph(s, 0).text_frame
set_runs(tf.paragraphs[0], "Thank you.")
last = [p for p in tf.paragraphs if p.runs][-1]
set_runs(last, "Code & data: github.com/john123lalala/sponsorcheck", size=24)
for p in tf.paragraphs[1:]:
    if p.runs and p._p is not last._p and p.runs[0].text.strip():
        p._p.getparent().remove(p._p)

# ---------------------------------------------------------------- narration (speaker notes), about 4.5 minutes
NOTES = [
    "Hi, I'm Xin Zhang. My project is SponsorCheck: a model that reads a job posting and tells international students "
    "whether it excludes candidates who need visa sponsorship.",
    "First, the problem.",
    "Every U.S. job posting has one sentence about work authorization, and it's often indirect: 'unable to sponsor', "
    "'must be a U.S. person' for export control, or 'able to obtain a Secret clearance', which means citizenship. Some "
    "sentences only look similar, like an equal-opportunity statement that mentions citizenship. As an international "
    "student I read dozens of these a day, and a mistake either wastes an application or hides a job that would accept me. "
    "Since hiding an open job is the costly error, precision on the excluded class matters most.",
    "Next, the approach.",
    "The input is a long posting, about 4,600 characters, mostly about the job itself. So I first extract the title and "
    "every sentence about sponsorship, citizenship, export control, clearance or work authorization. A classifier turns "
    "that into a probability that the posting excludes people who need sponsorship. Here are two real test postings: one "
    "that only considers citizens and green-card holders, and an equal-opportunity statement that is not an exclusion.",
    "I compare three models on the same input. A keyword rule, which the TA suggested because the inputs come from keyword "
    "search. A TF-IDF and logistic regression baseline. And my proposed model, DistilBERT, a small transformer fine-tuned "
    "end to end, because context should separate look-alikes like 'we do sponsor' and 'we do not sponsor'. Every "
    "hyperparameter, including three seeds per DistilBERT setting, was chosen on validation only.",
    "For training, I took posting URLs from the public SimplifyJobs lists and fetched the full text from company job-board "
    "APIs: 1,386 postings from 680 companies, labeled with LLM help under a written guideline. The test set is the part I "
    "designed: 47 companies across six sectors, up to five postings each, and I labeled all 201 myself from the full text, "
    "flagging 42 hard cases. No test company appears in training.",
    "Now the results.",
    "Here's the surprise. On validation, which comes from the same listing source as training, DistilBERT reaches 0.99 F1. "
    "On my test set of new companies it drops to 0.85, below the keyword rule and TF-IDF at about 0.92. Its precision is "
    "fine; it misses about a quarter of the exclusions.",
    "Why? Varda says it only hires U.S. persons who can access its technology without an export license. That's an "
    "exclusion, but DistilBERT gave it 0.001. In my training data, 14 of the 18 postings that mention an export license "
    "are labeled zero, because the company will apply for a license or only 'may' decline. In the test set the phrase "
    "means the opposite, and DistilBERT scored all 11 of those exclusions below 0.5, so it most likely learned the phrase, "
    "not the logic. On the right: the learned models made no false positives on look-alike hard cases, where the rule "
    "made five; no model understood 'authorized to work on an ongoing basis'; and reading the full posting instead of the "
    "extracted sentences drops TF-IDF from 0.92 to 0.77.",
    "So the input representation mattered more than model size, and a validation set from the same source hid the "
    "bigger model's shortcut. Next time I'd build validation like the test set, label at the sentence level, and combine "
    "the rule with a model in a browser extension that shows the evidence sentence. The hardest part was that many labels "
    "are judgment calls.",
    "Code and data are on GitHub. Thank you.",
]
for slide, script in zip(prs.slides, NOTES):
    notes(slide, script)

prs.save(dst)
print("saved", dst)
