"""D1 — Twelve pawn structures and what each turns into.

Draws docs/pawn-structures.md whole (the status line, how to read an entry, the twelve structures, how the app's
wording differs, the questions settled in the review) and checks it against backend/ace/reference/structures.py,
which is parsed with `ast` and never imported (it imports python-chess). The build fails when the document and the
code stop listing the same structures in the same order, the same pawns, or the same changes."""
import ast
import re

import records
from lib import Canvas, STATUS, text_width
from records import RecordError

ID, SLUG = "D1", "pawn-structures"

W = 3400
S = 14

DOC = "docs/pawn-structures.md"
CODE = "backend/ace/reference/structures.py"
PLAN = "PLAN.md"
TESTS = "backend/tests/test_reference.py"

# ------------------------------------------------------------------------------------------ what is expected
# The document's headings under "The structures", in order (docs/pawn-structures.md).
DOC_NAMES = (
    "Isolated queen's pawn", "Hanging pawns", "Carlsbad", "Maroczy bind", "Hedgehog", "Scheveningen",
    "Najdorf with …e5", "King's Indian chain", "Benoni", "French chain", "Stonewall", "Slav and Caro-Kann",
)
# The code's version of the same twelve names, in the same order (`Structure.name` in `STRUCTURES`). Eight are
# worded differently from the document's headings: three in capitals only (1, 2, 5), four with "structure" added
# (3, 6, 9, 12), and 7 with "with …e5" replaced by "structure". Drawn beside the document's, not in place of them.
RENAMED = 8
CODE_NAMES = (
    "isolated queen's pawn", "hanging pawns", "Carlsbad structure", "Maroczy bind", "hedgehog",
    "Scheveningen structure", "Najdorf structure", "King's Indian chain", "Benoni structure", "French chain",
    "Stonewall", "Slav and Caro-Kann structure",
)
# The side each entry of the document is written for (the label of its first plans line).
HOLDERS = ("White", "White", "White", "White", "Black", "Black", "Black", "White", "White", "White", "White",
           "Black")
# The document's level-2 headings, and how many list items the three sections drawn as cards have.
DOC_SECTIONS = ("How to read an entry", "The structures", "How the app's wording differs",
                "Questions settled in the review")
DOC_ITEMS = {"How to read an entry": 4, "How the app's wording differs": 3, "Questions settled in the review": 4}
DOC_STATUS = ("reviewed on 2026-12-17 and built into the app, in `backend/ace/reference/structures.py`. "
              "Change both together.")

P, C, CO = "push", "capture", "capture on"
# Every change, per structure in the document's order: (the document's words, a whole part of its "Can turn into"
# line; the code's `Change`s that state it, as (kind, side, squares) in the code's holder-as-White squares; the
# number of the structure the sentence names, or None). The parts of a structure joined by a space must be the
# document's line, and the `Change`s in order must be the code's.
CHANGES = (
    (("d4–d5 and an exchange dissolves it into an open, symmetrical centre.", ((P, "H", ("d4", "d5")),), None),
     ("A capture on c3 answered by bxc3 gives pawns on c3 and d4, and c3–c4 then makes hanging pawns.",
      ((CO, "O", ("c3",)),), 2)),
    (("d4–d5 makes a passed d-pawn or opens the centre.", ((P, "H", ("d4", "d5")),), None),
     ("c4–c5 leaves d4 backward and gives Black the d5 square.", ((P, "H", ("c4", "c5")),), None),
     ("An exchange on c4 or d4 leaves an isolated pawn.", ((CO, "O", ("c4",)), (CO, "O", ("d4",))), None)),
    (("b5xc6 answered by …bxc6 leaves a backward pawn on c6.", ((C, "H", ("b5", "c6")),), None),
     ("If Black takes on b5, the d5 pawn is isolated.", ((C, "O", ("c6", "b5")),), None),
     ("e3–e4 answered by …dxe4 gives White an isolated queen's pawn.", ((P, "H", ("e3", "e4")),), 1)),
    (("a knight exchanged on d5 changes it. Recapturing exd5 gives pressure on e7 down the e-file. Recapturing "
      "cxd5 opens the c-file.", ((CO, "O", ("d5",)),), None),),
    (("a successful …d5 opens the centre and usually frees Black.", ((P, "H", ("d3", "d4")),), None),
     ("…b5 undermines c4.", ((P, "H", ("b3", "b4")),), None)),
    (("…e5 gives the Najdorf structure below.", ((P, "H", ("e3", "e4")),), 7),
     ("…d5 answered by exd5 can leave Black with an isolated queen's pawn.", ((P, "H", ("d3", "d4")),), 1)),
    (("a piece exchanged on d5 and recaptured exd5 gives White a queenside majority and Black a kingside "
      "majority, which Black advances with …f5.", ((CO, "H", ("d4",)),), None),
     ("A successful …d5 equalises.", ((P, "H", ("d3", "d4")),), None)),
    (("c5xd6 opens the c-file.", ((C, "H", ("c5", "d6")),), None),
     ("…f5 answered by exf5 gives Black a mobile pawn centre if Black recaptures with the g-pawn.",
      ((P, "O", ("f7", "f5")),), None),
     ("…c6 challenges the head of the chain.", ((P, "O", ("c7", "c6")),), None)),
    (("e4–e5 answered by …dxe5 leaves White a passed d-pawn.", ((P, "H", ("e4", "e5")),), None),),
    (("…cxd4 answered by cxd4 fixes the centre.", ((C, "O", ("c5", "d4")),), None),
     ("…f6 answered by exf6 leaves Black a backward pawn on e6 but an open f-file.", ((P, "O", ("f7", "f6")),),
      None),
     ("dxc5 gives up the chain for piece play.", ((C, "H", ("d4", "c5")),), None)),
    (("an exchange on d4 answered by exd4 opens the e-file for White. Answered by cxd4, the centre becomes "
      "symmetrical.", ((CO, "O", ("d4",)),), None),),
    (("…c5 answered by dxc5 gives a symmetrical structure. …c5 followed by …cxd4 can leave White an isolated "
      "queen's pawn.", ((P, "H", ("c3", "c4")),), 1),
     ("…e5 opens the centre.", ((P, "H", ("e3", "e4")),), None)),
)
# The changes whose sentence names another of the twelve, as (from, to), in the document's order. Found the same
# way in the document's "Can turn into" lines and in the code's `Change` texts, and expected of both.
EDGES = ((1, 2), (3, 1), (6, 7), (6, 1), (12, 1))
# What each structure is called where another entry names it (lower case), for that search.
MENTIONS = ("isolated queen's pawn", "hanging pawns", "carlsbad", "maroczy", "hedgehog", "scheveningen", "najdorf",
            "king's indian", "benoni", "french", "stonewall", "slav")
# One change says "an isolated pawn" without "queen's", in the document and in the code alike. Drawn grey, to 1.
LOOSE = (2, 1, "an isolated pawn")
# The picture's two rows: the structures an arrow joins, placed so the arrows are short, and the rest.
ROW_A = (2, 1, 3, 12, 6, 7)
ROW_B = (4, 5, 8, 9, 10, 11)
# The short label on each arrow: (from, to) -> the move, as the document's sentence writes it.
ARROW_WORDS = {
    (1, 2): "a capture on c3 answered by bxc3, then c3–c4",
    (2, 1): "an exchange on c4 or d4 leaves “an isolated pawn”",
    (3, 1): "e3–e4 answered by …dxe4",
    (6, 7): "…e5",
    (6, 1): "…d5 answered by exd5: the pawn can be Black's",
    (12, 1): "…c5 followed by …cxd4: the pawn can be White's",
}
# The two tests the code makes beyond squares and files (`Structure.extra`, read in `_fits`), in words. {O} is the
# other side. The first is the code's own comment; the second paraphrases `len(files(their) & {"c", "e"}) == 1`.
EXTRA = {
    "": "",
    "maroczy": "{O}'s d- and e-pawns are still at home or one step forward",
    "slav": "{O} has exactly one of the c- and e-pawns",
}
# PLAN.md, phase 10, whole.
PLAN_PHASE_10 = (
    "- [x] An optional Reference category, off until chosen under **Panels**",
    "- [x] Opening card, from Lichess's list of named lines",
    "- [x] Endgame card, with exact results from Lichess's tablebase or files on disk",
    "- [x] Review the [pawn structures](docs/pawn-structures.md) for the Tabiya card",
    "- [x] Tabiya card, with known positions and twelve pawn structures",
    "- [x] Try all three cards with a real key: four analyses through Mammouth passed the policies and read "
    "correctly",
    "**Done when** a Najdorf game names its opening and where it left the named lines, and king and pawn against "
    "king shows which moves hold the result.",
)
# The tests under "# Tabiyas and pawn structures" in backend/tests/test_reference.py, in order.
TABIYA_TESTS = (
    "test_each_structure_is_recognised_for_either_colour",
    "test_every_structure_has_a_position_and_readable_words",
    "test_squares_and_sides_are_turned_round_for_black",
    "test_only_changes_that_can_be_played_are_listed",
    "test_an_exchange_is_not_a_piece_given_away",
    "test_a_hedgehog_is_shown_with_the_bind_but_without_the_smaller_structure",
    "test_tabiya_is_a_known_position_with_many_branches",
    "test_tabiya_agent_may_name_only_what_its_facts_name",
)
# ADR 14's own list of the structures (its quoted line): the document's twelve headings, in the document's order.
ADR14_LIST = ("Isolated queen's pawn, hanging pawns, Carlsbad, Maroczy bind, Hedgehog, Scheveningen, Najdorf with "
              "…e5, King's Indian chain, Benoni, French chain, Stonewall, Slav and Caro-Kann")


# ------------------------------------------------------------------------------------------ build-time reads
_BULLET = re.compile(r"- \*\*(Recognised when|White|Black|Can turn into):\*\* (.+)")
_HOLDER_NOTE = re.compile(r" \((?:Here )?Black is the side that has it\.\)$")


def read_document():
    lines = records.read(DOC).split("\n")
    m = re.fullmatch(r"\*\*Status:\*\* (.+)", lines[2]) if len(lines) > 4 else None
    if not m or not lines[4].startswith("The Tabiya card ("):
        raise RecordError(f"{DOC}: line 3 is not its Status, or line 5 is not its opening paragraph")
    doc = {"status": m.group(1), "intro": records.plain(lines[4]), "sections": {}, "structures": []}
    heads = [i for i, ln in enumerate(lines) if ln.startswith("## ")]
    records.expect(f"{DOC}: its sections", tuple(lines[i][3:] for i in heads), DOC_SECTIONS)
    for i, j in zip(heads, heads[1:] + [len(lines)]):
        doc["sections"][lines[i][3:]] = [ln for ln in lines[i + 1:j] if ln.strip()]
    for name, n in DOC_ITEMS.items():
        body = doc["sections"][name]
        if not all(re.match(r"(- |\d+\. )", ln) for ln in body):
            raise RecordError(f"{DOC}: {name!r} is no longer a plain list")
        records.expect(f"{DOC}: items under {name!r}", len(body), n)
        doc["sections"][name] = [records.plain(re.sub(r"^(- |\d+\. )", "", ln)) for ln in body]
    body = doc["sections"]["The structures"]
    starts = [i for i, ln in enumerate(body) if ln.startswith("### ")]
    if not starts or starts[0] != 0:
        raise RecordError(f"{DOC}: 'The structures' does not start with an entry")
    for k, (i, j) in enumerate(zip(starts, starts[1:] + [len(body)]), 1):
        h = re.fullmatch(r"### (\d+)\. (.+)", body[i])
        bullets = [_BULLET.fullmatch(ln) for ln in body[i + 1:j]]
        if not h or int(h.group(1)) != k or len(bullets) != 4 or not all(bullets):
            raise RecordError(f"{DOC}: entry {k} is not a numbered heading and four labelled lines")
        labels = [b.group(1) for b in bullets]
        if labels[0] != "Recognised when" or labels[3] != "Can turn into" or set(labels[1:3]) != {"White", "Black"}:
            raise RecordError(f"{DOC}: entry {k}'s lines are not Recognised when, two sides, Can turn into")
        when = bullets[0].group(2)
        if bool(_HOLDER_NOTE.search(when)) != (labels[1] == "Black"):
            raise RecordError(f"{DOC}: entry {k} does not say which side has it as its plans do")
        squares = {"White": [], "Black": []}
        for sentence in re.split(r"(?<=\.)\s+", _HOLDER_NOTE.sub("", when)):
            if sentence[:9] not in ("White has", "Black has"):
                raise RecordError(f"{DOC}: entry {k}: a test that starts with neither side: {sentence!r}")
            squares[sentence[:5]] += re.findall(r"\b[a-h][1-8]\b", sentence)
        doc["structures"].append({
            "n": k, "name": h.group(2), "holder": labels[1], "when": when, "squares": squares,
            "holder_plans": bullets[1].group(2), "other_plans": bullets[2].group(2), "other": labels[2],
            "turns": bullets[3].group(2)})
    return doc


def _const(node, what):
    try:
        return ast.literal_eval(node)
    except ValueError as e:
        raise RecordError(f"{CODE}: {what} is not a literal") from e


def read_code():
    source = records.read(CODE)
    tree = ast.parse(source)
    found = [n for n in tree.body if isinstance(n, ast.Assign) and len(n.targets) == 1
             and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "STRUCTURES"]
    if len(found) != 1 or not isinstance(found[0].value, ast.Tuple):
        raise RecordError(f"{CODE}: no single `STRUCTURES = (...)` tuple")
    kinds = {"push": P, "capture": C, "capture_on": CO}
    out = []
    for call in found[0].value.elts:
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == "Structure"
                and not call.args):
            raise RecordError(f"{CODE}: an entry of `STRUCTURES` is not `Structure(name=...)`")
        kw = {k.arg: k.value for k in call.keywords}
        extra = set(kw) - {"name", "headline", "has", "facing", "without", "facing_without", "holder", "other",
                           "changes", "extra"}
        if extra or not {"name", "headline", "holder", "other", "changes"} <= set(kw):
            raise RecordError(f"{CODE}: a `Structure` has fields the diagram does not know: {sorted(extra)}")
        s = {k: _const(v, k) for k, v in kw.items() if k != "changes"}
        for k, default in (("has", ()), ("facing", ()), ("without", ""), ("facing_without", ""), ("extra", "")):
            s.setdefault(k, default)
        if not isinstance(kw["changes"], ast.Tuple):
            raise RecordError(f"{CODE}: {s['name']}: `changes` is not a tuple")
        s["changes"] = []
        for ch in kw["changes"].elts:
            if not (isinstance(ch, ast.Call) and isinstance(ch.func, ast.Name) and ch.func.id in kinds
                    and not ch.keywords and len(ch.args) == (3 if ch.func.id == "capture_on" else 4)):
                raise RecordError(f"{CODE}: {s['name']}: a change is not push, capture or capture_on")
            args = [_const(a, "a change's argument") for a in ch.args]
            s["changes"].append({"kind": kinds[ch.func.id], "side": args[0], "squares": tuple(args[1:-1]),
                                 "text": args[-1], "call": ch.func.id})
        out.append(s)
    # the two rules of the document's "How the app's wording differs" that the source can be checked for
    texts = " ".join([t for s in out for t in (s["headline"], s["holder"], s["other"])]
                     + [ch["text"] for s in out for ch in s["changes"]])
    for word in ("…", "light", "dark"):
        if word in texts:
            raise RecordError(f"{CODE}: a text says {word!r}, which the document says the app does not")
    for phrase in ("queen's bishop", "king's bishop", "the b-pawn to {b5}"):
        if phrase not in texts:
            raise RecordError(f"{CODE}: no text says {phrase!r}, the document's example of the app's wording")
    if not re.search(r'item\.structure\.name == "Scheveningen structure" and item\.holder in hedgehogs', source):
        raise RecordError(f"{CODE}: `find` no longer leaves out the Scheveningen structure inside a hedgehog")
    return out


def read_plan():
    lines = records.read(PLAN).split("\n")
    if "### 10. Reference cards" not in lines:
        raise RecordError(f"{PLAN}: no phase 10, Reference cards")
    body = []
    for ln in lines[lines.index("### 10. Reference cards") + 1:]:
        if ln.startswith("#"):
            break
        if ln.strip():
            body.append(ln)
    records.expect(f"{PLAN}: phase 10", tuple(body), PLAN_PHASE_10)


def read_tests():
    text = records.read(TESTS)
    marker = "\n# Tabiyas and pawn structures\n"
    if text.count(marker) != 1:
        raise RecordError(f"{TESTS}: no single '# Tabiyas and pawn structures' part")
    part = re.split(r"^# ", text.split(marker)[1], maxsplit=1, flags=re.M)[0]   # up to the next part's comment
    records.expect(f"{TESTS}: the tests of tabiyas and pawn structures",
                   tuple(re.findall(r"^def (test_\w+)\(", part, re.M)), TABIYA_TESTS)


def mentions(n, text):
    """The other structures a sentence names, by number."""
    low = text.lower()
    return [k for k, word in enumerate(MENTIONS, 1) if k != n and word in low]


def turn(square, holder):
    """A square of the code (holder as White) in the document's colours."""
    return square if holder == "White" else f"{square[0]}{9 - int(square[1])}"


# ------------------------------------------------------------------------------------------ layout helpers
def row_cards(c, x, y, w, gap, specs, size=S):
    """A row of cards of equal height, measured over every card in the row. Returns the height."""
    n = len(specs)
    cw = (w - (n - 1) * gap) / n
    h = max(c.card(0, 0, cw, t, b, draw=False, size=size, status=k.get("status")) for t, b, _, k in specs)
    for i, (t, b, acc, k) in enumerate(specs):
        c.card(x + i * (cw + gap), y, cw, t, b, accent=acc, h=h, size=size, **k)
    return h


def band(c, x, y, title, accent="ink", status=None, extra=""):
    c.text(x, y + 22, title, 22, accent, bold=True)
    if status:
        c.status(x + text_width(title, 22, True) + 20, y + 4, status, extra)
    return y + 54


def status_strip(c, x0, x1, y, items):
    """items: (label, key, extra); key is a lib STATUS key or (label, accent, dash). Wraps at x1."""
    c.text(x0, y + 15, "Status", 15, "faint", bold=True)
    px0 = x0 + 80
    px = px0
    for lab, key, extra in items:
        lw = text_width(lab, 13.5, True) + 8
        if isinstance(key, tuple):
            plab, acc, dash = key
            pw = text_width(plab, 11.5, True) + 18
        else:
            pw = text_width(STATUS[key][0] + (f" · {extra}" if extra else ""), 11.5, True) + 18
        if px + lw + pw > x1:
            px = px0
            y += 34
        c.text(px, y + 15, lab, 13.5, "ink", bold=True)
        px += lw
        if isinstance(key, tuple):
            px += c.pill(px, y, plab, acc, 11.5, dash=dash) + 26
        else:
            px += c.status(px, y, key, extra) + 26
    return y + 42


# A board is drawn in its own fixed colours in both themes, so a white pawn stays white on a dark page.
SQ = 21
_LIGHT, _DARK, _EDGE, _WHITE, _BLACK = "#ead9b8", "#b58b62", "#6b5237", "#ffffff", "#1e2430"


def board(c, x, y, white, black):
    """An 8 by 8 board, White at the bottom, with the pawns on the squares named. Returns its height."""
    parts = []
    for f in range(8):
        for r in range(8):
            col = _DARK if (f + r) % 2 == 0 else _LIGHT
            parts.append(f'<rect x="{x + f * SQ}" y="{y + (7 - r) * SQ}" width="{SQ}" height="{SQ}" fill="{col}"/>')
    parts.append(f'<rect x="{x}" y="{y}" width="{8 * SQ}" height="{8 * SQ}" fill="none" stroke="{_EDGE}" '
                 f'stroke-width="1.4"/>')
    for squares, fill_, stroke_ in ((white, _WHITE, _BLACK), (black, _BLACK, _WHITE)):
        for sq in squares:
            cx = x + ("abcdefgh".index(sq[0]) + 0.5) * SQ
            cy = y + (8 - int(sq[1]) + 0.5) * SQ
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="7.3" fill="{fill_}" stroke="{stroke_}" '
                         f'stroke-width="1.5"/>')
    c.add("\n".join(parts), y + 8 * SQ)
    for f in range(8):
        c.text(x + (f + 0.5) * SQ, y + 8 * SQ + 13, "abcdefgh"[f], 10.5, "faint", anchor="middle")
    for r in (1, 8):
        c.text(x - 6, y + (8 - r + 0.5) * SQ + 4, str(r), 10.5, "faint", anchor="end")
    return 8 * SQ + 18


def files_words(files):
    if not files:
        return ""
    names = [f"{f}-" for f in files]
    return f"none on the {' or '.join(names)}file"


def side_words(side, squares, without):
    bits = []
    if squares:
        bits.append(f"pawn{'s' if len(squares) > 1 else ''} on {', '.join(squares)}")
    if without:
        bits.append(files_words(without))
    return f"**{side}:** " + ("; ".join(bits) if bits else "no test")


def card_lines(s):
    """What `structures.py` tests for one structure, in the document's colours."""
    out = [f"`{s['code']['name']}`", side_words(s["holder"], s["has"], s["code"]["without"]),
           side_words(s["other"], s["facing"], s["code"]["facing_without"])]
    if s["code"]["extra"]:
        out.append("and " + EXTRA[s["code"]["extra"]].replace("{O}", s["other"]))
    out.append(f"Changes: {len(CHANGES[s['n'] - 1])} in the document, {len(s['code']['changes'])} in the code")
    return out


def change_words(ch, s):
    """One `Change` of the code, in the document's colours."""
    side = s["holder"] if ch["side"] == "H" else s["other"]
    sq = [turn(q, s["holder"]) for q in ch["squares"]]
    if ch["kind"] == P:
        return f"{side} pawn {sq[0]}–{sq[1]}"
    if ch["kind"] == C:
        return f"{side} pawn {sq[0]}x{sq[1]}"
    return f"{side} takes on {sq[0]}"


# ------------------------------------------------------------------------------------------ the diagram
def build():
    doc, code = read_document(), read_code()
    read_plan()
    read_tests()
    adr = [a for a in records.adrs() if a["n"] == 14]
    if len(adr) != 1 or adr[0]["status"].lower() not in STATUS:
        raise RecordError("docs/adr: no ADR 14 with a status the diagram can draw")
    adr = adr[0]
    if ADR14_LIST not in records.read(adr["file"]):
        raise RecordError(f"{adr['file']}: its list of the structures is no longer the one the diagram quotes")

    # the document and the code list the same structures, in the same order
    records.expect(f"{DOC}: the structures' headings", tuple(s["name"] for s in doc["structures"]), DOC_NAMES)
    records.expect(f"{CODE}: the names in `STRUCTURES`", tuple(s["name"] for s in code), CODE_NAMES)
    records.expect(f"{DOC}: the side each entry is written for", tuple(s["holder"] for s in doc["structures"]),
                   HOLDERS)
    records.expect(f"{DOC}: its status line", doc["status"], DOC_STATUS)
    records.expect(f"{CODE}: the values of `Structure.extra`", sorted({s["extra"] for s in code}), sorted(EXTRA))
    structures = []
    for d, k in zip(doc["structures"], code):
        s = dict(d, code=k)
        s["has"] = sorted(turn(q, d["holder"]) for q in k["has"])
        s["facing"] = sorted(turn(q, d["holder"]) for q in k["facing"])
        # the same pawns: the squares the document's test names for each side are the squares the code tests
        records.expect(f"{CODE}: {k['name']}: the holder's pawns, against {DOC}", s["has"],
                       sorted(d["squares"][d["holder"]]))
        records.expect(f"{CODE}: {k['name']}: the other side's pawns, against {DOC}", s["facing"],
                       sorted(d["squares"][d["other"]]))
        # the same changes: the document's line is the literal's parts, and the code's `Change`s are the literal's
        rows = CHANGES[d["n"] - 1]
        records.expect(f"{DOC}: {d['name']}: Can turn into", d["turns"], " ".join(r[0] for r in rows))
        records.expect(f"{CODE}: {k['name']}: its changes",
                       tuple((ch["kind"], ch["side"], ch["squares"]) for ch in k["changes"]),
                       tuple(t for r in rows for t in r[1]))
        structures.append(s)
    # the same transformations: which other structure a change names, in the document and in the code
    doc_edges, code_edges, row_edges = [], [], []
    for s in structures:
        for words, triples, target in CHANGES[s["n"] - 1]:
            doc_edges += [(s["n"], t) for t in mentions(s["n"], words)]
            if target:
                row_edges.append((s["n"], target))
        for ch in s["code"]["changes"]:
            code_edges += [(s["n"], t) for t in mentions(s["n"], ch["text"])]
    records.expect(f"{DOC}: the changes that name another structure", tuple(doc_edges), EDGES)
    records.expect(f"{CODE}: the changes that name another structure", tuple(code_edges), EDGES)
    records.expect("D1: the targets its own table of changes records", tuple(row_edges), EDGES)
    loose_code = [ch["text"] for ch in structures[LOOSE[0] - 1]["code"]["changes"] if LOOSE[2] in ch["text"]]
    if LOOSE[2] not in structures[LOOSE[0] - 1]["turns"] or len(loose_code) != 2:
        raise RecordError(f"{DOC} or {CODE}: hanging pawns no longer leave {LOOSE[2]!r}")
    arrows = list(EDGES[:1]) + [LOOSE[:2]] + list(EDGES[1:])          # numbered in the document's order
    records.expect("D1: the picture's rows", (sorted(ROW_A), sorted(ROW_A + ROW_B)),
                   (sorted({n for e in arrows for n in e}), list(range(1, len(DOC_NAMES) + 1))))
    number = {e: i for i, e in enumerate(arrows, 1)}
    records.expect("D1: the names the code words differently from the document",
                   sum(1 for a, b in zip(DOC_NAMES, CODE_NAMES) if a != b), RENAMED)
    n_rows = sum(len(r) for r in CHANGES)
    n_changes = sum(len(s["code"]["changes"]) for s in structures)
    by_n = {s["n"]: s for s in structures}

    c = Canvas(ID, "Twelve pawn structures and what each turns into",
               "The Tabiya card (ADR 14) recognises twelve pawn structures by where the pawns stand, for either "
               "colour, and shows each side's usual plans and the pawn moves and exchanges that change the "
               "structure. This diagram draws `docs/pawn-structures.md` whole and compares it at build time with "
               "`backend/ace/reference/structures.py`: the same twelve structures in the same order, the same "
               "pawns, the same changes. **The card is optional and off until chosen. The document says its "
               "entries were written from general chess knowledge and not checked against a book or database.**",
               W, "docs/pawn-structures.md (whole: the status line, How to read an entry, The structures 1 to 12, "
               "How the app's wording differs, Questions settled in the review); docs/adr/0014 (Decision: the "
               "table of cards, Tabiya; Consequences); PLAN.md, phase 10; backend/ace/reference/structures.py "
               "(`STRUCTURES`, `find`, `_fits`: read as a check, not imported); backend/tests/test_reference.py "
               "(the names of the tests of tabiyas and pawn structures)")
    X0, X1 = c.x0, c.x1
    WW = X1 - X0
    y = c.y

    # ---- status strip
    y = status_strip(c, X0, X1, y, [
        ("ADR 14", adr["status"].lower(), adr["date"].replace("-", ".")),
        ("The Tabiya card", "optional", "ADR 14, Decision"),
        ("The Tabiya card", "built", "PLAN.md, phase 10: its box is ticked"),
        ("The Tabiya card", "tested", f"{len(TABIYA_TESTS)} tests in backend/tests/test_reference.py"),
        ("The three Reference cards", "tried", "PLAN.md, phase 10: four analyses through Mammouth"),
        ("docs/pawn-structures.md", ("Reviewed 2026-12-17 and built into the app", "teal", None), ""),
    ])
    y += c.para(X0, y, WW, f"**The document's status line, whole:** {doc['status']} **Its opening paragraph:** "
                f"{doc['intro']} PLAN.md, phase 10 ticks “Review the pawn structures for the Tabiya card” and "
                "“Tabiya card, with known positions and twelve pawn structures”, and “Try all three cards with a "
                "real key: four analyses through Mammouth passed the policies and read correctly”, which does not "
                "say how many of the four were of the Tabiya card; its **Done when** line names the Opening and "
                "Endgame cards only. Tested means with a fake model, as everywhere in this family.",
                14.5, "muted") + 34

    # ---- band 1: the picture
    y = band(c, X0, y, "The twelve structures, and the changes that lead from one to another "
             "(docs/pawn-structures.md, The structures)")
    cw, G, g = 410, 230, 40
    lines = {s["n"]: card_lines(s) for s in structures}
    tw = cw - 32 - 14 - 8 * SQ - 16                      # the text column beside the board
    text_h = max(sum(c.para(0, 0, tw, ln, 13, draw=False) + 5 for ln in lines[n]) for n in lines)
    H = 66 + max(8 * SQ + 18, text_h) + 14

    def draw_card(n, x, yy):
        s = by_n[n]
        c.card(x, yy, cw, f"{n}. {s['name']}", [], "grey", h=H, anchor=f"s{n}",
               sub=f"{s['holder']} has it in the document · docs/pawn-structures.md, {n}")
        white = s["has"] if s["holder"] == "White" else s["facing"]
        black = s["facing"] if s["holder"] == "White" else s["has"]
        board(c, x + 30, yy + 66, white, black)
        ty = yy + 62
        for i, ln in enumerate(lines[n]):
            ty += c.para(x + 30 + 8 * SQ + 16, ty, tw, ln, 13, "blue" if i == 0 else "ink") + 5

    ry = y
    rh = 0                                               # set below; the region is drawn first, behind everything
    mark = len(c.out)
    y += 30
    c.text(X0 + 28, y + 16, "Six that an arrow joins: a change of one names another (placed so the arrows are "
           "short; the numbers before the names are the document's)", 15, "muted", bold=True)
    y += 34
    lane1, lane2 = y + 26, y + 74
    y0 = y + 122
    gaps = [G, G, g, g, G]
    xs = [X0 + 28 + (WW - 56 - 6 * cw - sum(gaps)) / 2]
    for gp in gaps:
        xs.append(xs[-1] + cw + gp)
    xa = dict(zip(ROW_A, xs))
    for n in ROW_A:
        draw_card(n, xa[n], y0)

    def lab(e):
        return f"**{number[e]}** · {ARROW_WORDS[e]}"

    # 1 -> 2 and 2 -> 1, in the gap between them; 3 -> 1; 6 -> 7
    c.arrow([(xa[1], y0 + H * 0.3), (xa[2] + cw, y0 + H * 0.3)], "blue", label=lab((1, 2)), lw=G - 40)
    c.arrow([(xa[2] + cw, y0 + H * 0.74), (xa[1], y0 + H * 0.74)], "grey", label=lab((2, 1)), lw=G - 40)
    c.arrow([(xa[3], y0 + H * 0.5), (xa[1] + cw, y0 + H * 0.5)], "blue", label=lab((3, 1)), lw=G - 40)
    c.arrow([(xa[6] + cw, y0 + H * 0.5), (xa[7], y0 + H * 0.5)], "blue", label=lab((6, 7)), lw=G - 40)
    # 6 -> 1 and 12 -> 1, over the cards between, each in its own lane
    c.arrow([(xa[6] + cw * 0.5, y0), (xa[6] + cw * 0.5, lane1), (xa[1] + cw * 0.35, lane1), (xa[1] + cw * 0.35, y0)],
            "blue")
    c.label(xa[12] + cw * 0.5, lane1, lab((6, 1)), "blue")
    c.arrow([(xa[12] + cw * 0.5, y0), (xa[12] + cw * 0.5, lane2), (xa[1] + cw * 0.65, lane2),
             (xa[1] + cw * 0.65, y0)], "blue")
    c.label(xa[3] + cw * 0.5, lane2, lab((12, 1)), "blue")
    y = y0 + H + 44
    c.text(X0 + 28, y + 16, "Six whose changes name no other of the twelve: each change is in the table below",
           15, "muted", bold=True)
    y += 34
    gb = (WW - 56 - 6 * cw) / 5
    for i, n in enumerate(ROW_B):
        draw_card(n, X0 + 28 + i * (cw + gb), y)
    y += H + 26
    y += c.legend(X0 + 28, y, [
        ("box", "grey", "a structure, with the document's number and heading"),
        ("arrow", "blue", "a change whose sentence names another of the twelve, in the document and in the code"),
        ("arrow", "grey", "a change that says only “an isolated pawn”, in both"),
    ], maxw=WW - 56) + 6
    y += c.para(X0 + 28, y, WW - 56, "Each board shows the pawns `structures.py` tests for, turned to the colours "
                "the document's entry uses, White at the bottom; the build fails unless they are the squares the "
                "document's **Recognised when** names. Blue is the code's name for the structure. "
                "“none on the c-file” is the code's `without` or `facing_without`. Only the pawns named matter "
                "(docs/pawn-structures.md, How to read an entry).", 13.5, "muted") + 18
    rh = y - ry
    c.out.insert(mark, "")                               # keep the region behind the cards and arrows
    saved = c.out[mark + 1:]
    del c.out[mark + 1:]
    c.region(X0, ry, WW, rh, "The Tabiya card: pawn structures · optional (ADR 14)", "amber")
    c.out.extend(saved)
    y += 44

    # ---- band 2: every change, whole
    y = band(c, X0, y, f"Every change: {n_rows} rows for the document's twelve “Can turn into” lines, "
             f"{n_changes} changes in the code's `STRUCTURES`")
    cols = [("From", 300, {"bold": True}), ("Can turn into: the document's words, whole", 1130),
            ("Names another of the twelve (the diagram's reading of the sentence)", 500), ("Arrow", 80),
            ("`Change` in `structures.py`, as written: the holder as White, H the holder, O the other side", 660,
             {"accent": "blue"}),
            ("The same in the document's colours (computed here)", WW - 2670, {"accent": "blue"})]
    rows = []
    for s in structures:
        for i, (words, triples, target) in enumerate(CHANGES[s["n"] - 1]):
            chs = s["code"]["changes"]
            mine = [ch for ch in chs if (ch["kind"], ch["side"], ch["squares"]) in triples]
            e = (s["n"], target) if target else (LOOSE[:2] if (s["n"] == LOOSE[0] and LOOSE[2] in words) else None)
            if target:
                names = f"{target}. {by_n[target]['name']}"
            elif e:
                names = f"No: it says “{LOOSE[2]}”, not “{MENTIONS[0]}”. Drawn grey, to 1"
            else:
                names = "—"
            written = "\n".join("`%s(%s)`" % (ch["call"], ", ".join(f'"{a}"' for a in (ch["side"],) + ch["squares"]))
                                for ch in mine)
            rows.append([f"{s['n']}. {s['name']}" if i == 0 else "", words, names, str(number[e]) if e else "—",
                         written, "\n".join(change_words(ch, s) for ch in mine)])
    y += c.table(X0, y, cols, rows, size=S, anchor="changes") + 16
    y += c.para(X0, y, WW, "**How to read it.** The document's line is cut at sentence ends into the parts the code "
                "states as one `Change` each (or two, for the exchange on c4 or d4); the build fails unless the "
                "parts joined are the document's line and the `Change`s in order are the code's. A push or a "
                "capture is a pawn's move from one square to another; `capture_on` is any capture on that square "
                "by the side named, which the app counts only as an exchange (How to read an entry, below). "
                f"**{len(EDGES)} of the {n_rows} rows name another of the twelve**, and one more says only “an "
                "isolated pawn”. ADR 14 says of the changes: “Some lead to another of the twelve, and the entry "
                "says so; most only describe what the change leaves”; the document says “lead to another "
                "structure”. The count is the diagram's own.", 14, "muted") + 40

    # ---- band 3: each structure, whole
    y = band(c, X0, y, "Each structure: how it is recognised and each side's plans "
             "(docs/pawn-structures.md, The structures, 1 to 12)")
    cols = [("Structure", 240, {"bold": True}), ("Name in `structures.py`", 250, {"accent": "blue"}),
            ("Has it", 80), ("Recognised when", 820), ("Plans of the side that has it", 920),
            ("Plans of the other side", WW - 2310)]
    rows = []
    for s in structures:
        rows.append([f"{s['n']}. {s['name']}", f"`{s['code']['name']}`", s["holder"], s["when"],
                     f"**{s['holder']}:** {s['holder_plans']}", f"**{s['other']}:** {s['other_plans']}"])
    y += c.table(X0, y, cols, rows, size=S, anchor="structures") + 16
    y += c.para(X0, y, WW, "Every cell but the second is the document's, whole. The second is the code's name, "
                "which the Tabiya card's sentences use: eight of the twelve are worded differently from the "
                f"document's headings. ADR 14 names the same twelve in the same order: “{ADR14_LIST}”, and says the "
                "app recognises “twelve structures”.", 14, "muted") + 40

    # ---- band 4: how to read an entry
    y = band(c, X0, y, "How to read an entry (docs/pawn-structures.md, How to read an entry)")
    titles = ("Written for one side, recognised for both", "Recognised when", "Can turn into",
              "What counts as an exchange")
    y += row_cards(c, X0, y, WW, 32, [(t, [b], "grey", {"bullets": False})
                                      for t, b in zip(titles, doc["sections"]["How to read an entry"])]) + 40

    # ---- band 5: how the app's wording differs
    y = band(c, X0, y, "How the app's wording differs (docs/pawn-structures.md, How the app's wording differs)")
    titles = ("Bishops and squares", "Black's moves", "A hedgehog and the Scheveningen inside it")
    checks = ("no text in `structures.py` says “light” or “dark”, and its texts say “queen's bishop” and "
              "“king's bishop”.",
              "no text in `structures.py` has “…”, and one says “the b-pawn to {b5}”.",
              "`find` in `structures.py` leaves out `Scheveningen structure` for a side that has a `hedgehog`.")
    y += row_cards(c, X0, y, WW, 32, [(t, [b, f"[[blue|Checked at build time:]] {k}"], "blue", {"bullets": False}) for t, b, k in
                                      zip(titles, doc["sections"]["How the app's wording differs"], checks)]) + 40

    # ---- band 6: the review
    y = band(c, X0, y, "Questions settled in the review (docs/pawn-structures.md, Questions settled in the review)")
    y += row_cards(c, X0, y, WW, 32, [(f"Question {i}", [b], "grey", {"bullets": False}) for i, b in
                                      enumerate(doc["sections"]["Questions settled in the review"], 1)]) + 30
    return c
