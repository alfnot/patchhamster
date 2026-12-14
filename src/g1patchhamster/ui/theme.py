"""The dark Nord Modular G1 theme: one palette, one stylesheet.

Deliberately Qt-free, like ``ui/data.py``. It holds colour *values* and the
contrast arithmetic used to choose them, so the palette can be checked in a
headless test without a QApplication (see ``tests/test_ui_theme.py``). The
QPalette that goes with it lives in ``cli/gui.py``, where the QApplication is.

Four meanings, four hues - and no hue does two jobs:

======  ===================  =============================================
Hue     Meaning              Where
======  ===================  =============================================
red     **selected**         filter pills, checked boxes, the current row
gold    title / action       header brand, section headings, buttons
blue    tag                  tag chips in the list and in the detail panel
grey    category / surface   category chips, panels, list
======  ===================  =============================================

Two decisions worth writing down, because both were forced by measurement
rather than taste:

**1. The selected-red is lighter here than on a light background.**
``#A04038`` was chosen as oklch(0.5 0.13 27) against white, where it reaches
6.39:1. Against this theme's panel grey it manages only 2.29:1 - a filled
pill would barely read as filled. The OKLab distance says the same thing
independently (0.259 here versus 0.516 on white), so this is a real loss of
legibility, not an artefact of the WCAG formula being pessimistic in the
dark range. ``SELECTED`` is therefore the *same* colour lifted in lightness
only - oklch(0.58 0.143 27), identical hue, near-identical chroma. It is the
narrowest value that clears both thresholds at once: 3.17:1 against the
panel (WCAG 1.4.11 for non-text UI) and 4.62:1 for white text on it (AA).
Above roughly #C2544C the text contrast falls below 4.5:1, below roughly
#BE504A the fill stops separating from the panel. The meaning is unchanged:
red still means selected and nothing else.

**2. Gold, not orange, for the accent.** Orange sits about 30 degrees from
red in hue; gold sits about 60. Measured as OKLab distance to the
selected-red after simulating dichromacy, a muted orange (#C07A45) keeps
0.144 under deuteranopia against gold's 0.239 - a third less separation
between the two colours that must never be confused, since one of them
means "selected". Gold also stays clear of the blue used for tags.

Hover states change the *border*, never the fill. Lightening a selected
pill on hover would push white text below 4.5:1; darkening it would push
the fill below 3:1 against the panel. There is no room to move the fill in
either direction, so the hover ring carries it instead.
"""

from __future__ import annotations

from pathlib import Path

# Qt draws a check box's tick with the platform style, which ignores the
# QSS background we set below - a checked box would be a red square with
# nothing in it. A QSS `image:` replaces the tick, but only from a file or
# Qt resource path: a base64 `data:` URI is silently ignored (measured
# offscreen - the rendered indicator was pixel-identical to no image at
# all, while the same SVG as a file drew the tick). Hence a real asset.
# Arbeitspaket 10 must make sure this file ends up inside the bundle.
_CHECK_ICON = Path(__file__).with_name("assets") / "check.svg"
#: The same tick in TEXT_MUTED, for a ticked box that is greyed out (the
#: toggle under the column browser, Aufgabe 448).
_CHECK_ICON_DIM = Path(__file__).with_name("assets") / "check_dim.svg"

# --- base greys -------------------------------------------------------
# Never pure black. A slight blue-grey cast (oklch hue ~250, chroma 0.007)
# keeps large areas from looking like a dead LCD without reading as "blue".
BASE = "#1C1E20"        # window behind everything, splitter gutters
SUNKEN = "#212427"      # the result list - the one surface you look *into*
SURFACE = "#26292C"     # side panel, detail panel
RAISED = "#2E3236"      # header bar, group boxes, table header row
CONTROL = "#31353A"     # input fields, unselected pills, buttons
CONTROL_HOVER = "#3A3F45"
ROW_ALT = "#2A2D31"     # alternating table rows
BORDER = "#3A3E43"
BORDER_HI = "#4A4F55"
# A scrollbar is the only hint that a panel continues past its edge, so its
# handle is lifted clear of the ordinary border grey: 2.28:1 against the
# panel rather than BORDER_HI's 1.75:1, which was too quiet to find.
SCROLL_HANDLE = "#585E65"

# An empty tick box is a control the eye has to find before it can be used,
# so WCAG 1.4.11 asks 3:1 of its outline - and BORDER_HI manages only
# 1.89:1 on the list and 1.67:1 on an alternating row. This is the least
# loud grey that clears 3:1 against both (4.07:1 and 3.61:1); brighter
# would make 50681 empty boxes shout. Measured, not chosen by eye.
CHECK_BORDER = "#7C838B"

# --- text -------------------------------------------------------------
# Warm off-white rather than #FFFFFF: pure white on a dark surface glares,
# and the warm cast ties in with the gold accent.
TEXT = "#E8E5E1"        # 11.65:1 on SURFACE
TEXT_MUTED = "#A9A5A0"  # 5.97:1 on SURFACE
TEXT_DIM = "#7A7671"    # 3.24:1 - decoration and disabled only, never prose

# --- accent: brand and focus ------------------------------------------
# Gold no longer means "action" - it now means "this is the application
# itself": the brand line, the banner naming the current view, the focus
# ring, the preview affordance in a row. Actions moved to a red of their
# own (Auftraggeber, 2026-08-11) and the brand deliberately stayed behind,
# so origin and action remained two readable layers rather than one. That
# action red is gone again since Auftrag 8 - buttons are outlined in
# SELECTED now - but the split it created is why gold means only this.
# Gold's hover, dim and text companions were deleted with that change: they
# existed only for the button rule, which is red now, and a colour nobody
# uses is a colour that drifts unnoticed.
ACCENT = "#C9A227"          # oklch(0.73 0.138 90), 6.05:1 on SURFACE

# --- brand: the icon's own three colours -------------------------------
# Auftraggeber, 2026-08-13. Read out of assets/icon/g1patchhamster.svg,
# not sampled from a rendered PNG - the three fills in that file are these
# three literals. They are the hamster's colours and they answer to the
# G1's front panel, not to this window's palette.
#
# KEPT SEPARATE ON PURPOSE, even where a value comes close. BRAND_RED sits
# 0.081 in OKLab from SELECTED, which is near enough to look like a
# variation of it and far enough to be a different colour - exactly the
# situation in which folding two constants into one loses information that
# nobody can recover later. They answer to different authorities: SELECTED
# to the contrast thresholds in this file, BRAND_RED to the artwork. If the
# icon is redrawn, BRAND_RED moves and nothing else may.
#
# WHAT THEY ARE AND ARE NOT FOR: all three are fills inside the drawing,
# and none of them is a colour for text. The window renders the icon as a
# picture, so these three are never named by the stylesheet at all - they
# exist here so that the palette is one file, and so the test that ties
# them to the SVG has something to compare against. The readable relative
# of BRAND_RED, for the header mark up to Aufgabe 525, is BRAND_RED_TEXT
# below.
#   BRAND_RED    ears and ring
#   BRAND_DARK   the face fill. NEVER text: 1.13:1 on RAISED, 1.00:1 on
#                SURFACE - it is within rounding of the panel it would sit
#                on. It is a colour to put other colours on top of.
#   BRAND_CREAM  eyes and stripe. Only ever on BRAND_DARK (12.86:1) or
#                BRAND_RED (5.17:1), which is to say: only inside the icon.
BRAND_RED = "#C8102E"       # the artwork's red. 2.20:1 on RAISED - never text
BRAND_DARK = "#23273F"      # icon fill only, never text
BRAND_CREAM = "#F2F0EB"     # icon fill only

# The brand red made readable, and nothing else. Auftraggeber, 2026-08-13,
# one round after the logotype exemption - which held, but "allowed to be
# unreadable" is a poor thing to ship when a colour exists that is both.
#
# BRAND_RED itself does not move: it is the icon, and the icon is drawn.
# This is that colour lifted in lightness at constant hue (22.3 deg), the
# same operation SELECTED got against white - oklch(0.702 0.170 22.3).
#
# WHICH THRESHOLD, measured rather than assumed: the mark renders at 20.0px
# (15pt at 96 dpi) in weight 600. WCAG calls text large at 18.66px *bold*
# or 24px otherwise, and weight 600 is demibold - it sits exactly on the
# word the rule turns on. So the stricter reading is taken and the colour
# clears 4.5:1 rather than 3:1. It measures 4.53:1 on RAISED. Nothing here
# depends on winning that argument.
#
# WHY NOT MORE CHROMA: at this lightness the hue runs out of sRGB. Holding
# 0.207 would clip to #FF6569 - a colour whose hue is whatever the clamp
# leaves, not the icon's. 0.170 is the most chroma this hue keeps honestly.
#
# Distances: 0.128 from SELECTED and 0.127 from SELECTED_RING, both well
# clear of the 0.084 this file calls plainly visible.
#
# Written down because it was true for one day: this colour sat 0.078 from
# the old ACTION red, which was under that floor. The two never met on
# screen - ACTION had had no reference in the stylesheet since Auftrag 4 -
# and it was deleted outright in Auftrag 8. If a separate action colour is
# ever wanted again, it has to be chosen against this one, not against the
# value that used to be there.
#
# **Retired from the mark since Aufgabe 525** (C1; variant D, decided by
# the Auftraggeber on 2026-10-23): the name in the header is TEXT now and
# its addition "G1" TEXT_MUTED - see the rules for QLabel#brand and
# QLabel#brandSuffix. Kept, not deleted, by the same decision: it is still
# the one readable relative of BRAND_RED, and the stylesheet names it
# nowhere any more (tests/test_ui_theme.py holds that).
BRAND_RED_TEXT = "#F76D6D"  # 4.53:1 on RAISED - was the mark's, unused since Aufgabe 525

# --- selected (red) ---------------------------------------------------
SELECTED = "#C0524A"          # oklch(0.58 0.143 27)
SELECTED_RING = "#F0A8A0"     # hover ring; the fill cannot move, see above
SELECTED_TEXT = "#FFFFFF"     # 4.62:1 on SELECTED
SELECTED_ROW = "#5E332E"      # current table row
SELECTED_ROW_TEXT = "#F2EFEB"

# --- category chips (grey) --------------------------------------------
# The fill is what says "this patch has a category" against the hollow
# dashed marker that says it has none (Auftrag 14.2), so it has to read as
# filled on every row background the list can put behind it: the plain row,
# the alternating row, and the red current row. WCAG contrast alone is a
# poor guide here - it is blind to hue, and against the red row it rates
# every grey at about 1.1:1. Measured as OKLab distance instead, this fill
# sits at 0.155 from the list and 0.084 from the current row, against the
# 0.037 of the alternating-row stripe that is plainly visible in the same
# window. That stripe is the calibration: two to four times it is enough.
CHIP_FILL = "#454C53"
CHIP_BORDER = "#565D65"
CHIP_TEXT = "#D8D4D0"

# A patch with no category: hollow and dashed, never filled (Auftrag 14.2).
UNDETERMINED_BORDER = "#5C6167"
UNDETERMINED_TEXT = "#8B8781"
OVERFLOW_TEXT = "#8B8781"

# --- tag chips (blue) -------------------------------------------------
TAG_FILL = "#2F485F"
TAG_BORDER = "#43678A"
TAG_TEXT = "#9CC4E4"

# --- own category chips (muted turquoise) ----------------------------
# The chip of an own category ("Live-Set") beside those of the fixed
# Oberkategorien (Aufgabe 491, S-3). Filled, as every present category is
# (Auftrag 14.2 - hollow is the patch without one), the pill of a category,
# and told apart twice over: a tint where the fixed ones are grey, and a
# ring drawn half again as thick and bright enough to read on its own fill
# - so the difference survives greyscale too.
#
# **Turquoise, the hue of "effect" in the fingerprint, but muted** (decision
# of the Auftraggeber of 2026-10-18, Aufgabe 495, Punkt 7: the violet of
# Aufgabe 491 did not please; of three muted tones shown, T3, the quietest):
# the hue of FINGERPRINT["effect"] (oklch h 192), the ring at 37 % of its
# chroma (0.042 against 0.115) and no lighter (L 0.527 against 0.670; 0.641
# in Aufgabe 495), so the chip is not read as a part of the strip - 0.160
# in OKLab from it (0.078 in Aufgabe 495).
# Measured (Bericht 495, f_tuerkis.py): the fill 0.120 / 0.084 / 0.089 in
# OKLab from the list, the alternating row and the current row, 0.043 from
# the grey chip and 0.045 from the tag; the text 6.85:1 on the fill. Until
# Aufgabe 494: #4B3F5E, #9A86C0, #DCCDF2 (violet).
#
# **The ring quieter** (decision of 2026-10-18, Aufgabe 496, 3: the colour
# good, the bright ring too loud; of three steps shown, R2): darker, near
# the fill - its hue and chroma kept, L 0.527 instead of 0.641. It stays
# the second mark beside the tint (Bericht 491, S-a): half again as thick
# as the ring of the grey chip, and lighter than its fill by more than
# that one is - 1.92:1 against 1.31:1 (Bericht 496, f_ring.py). It no
# longer reaches 3:1 as a border; the edge of the chip is its fill, 0.120
# OKLab from the list. Until Aufgabe 495: #6F9593, 3.06:1 on the fill.
OWN_CHIP_FILL = "#314644"
OWN_CHIP_BORDER = "#4D7371"
OWN_CHIP_TEXT = "#C6D9D7"

# --- the G1 display in the header (Aufgabe 528) ------------------------
# The colours of the G1's LCD, decided by the Auftraggeber on 2026-10-23
# (Bericht 527, F-2 (b)): a yellow-green ground, dark type, a dark frame.
# **Outside the four hues on purpose**, like the hamster's own colours
# above: the display stands for the instrument's, and it says neither
# "selected" nor "title or action" nor "tag" - it is a picture of a piece
# of hardware with text in it. Measured (Bericht 528): the type 8.42:1 on
# the ground, the ground 6.78:1 on RAISED, so the display reads as a
# surface of its own; the frame is 9.91:1 from the ground and only 1.46:1
# from RAISED - it edges the ground, not the bar. The values are the
# guide values of the draft.
LCD_GROUND = "#B9C43A"
LCD_TEXT = "#1C2410"
LCD_FRAME = "#111111"
# **Dimmed since Aufgabe 530** (B6, Auftraggeber 2026-10-23): ten seconds
# after the last thing the display had to say, and from the start, it
# shows these - an LCD with its backlight off, darker and greyer. The
# ground keeps the hue of LCD_GROUND (66 degrees) at less than half its
# saturation (0.24 against 0.54) and about half its luminance (0.261
# against 0.501); the type loses its green too. Measured: the type 5.04:1
# on the dimmed ground (WCAG asks 4.5), the ground 3.82:1 on RAISED - still
# a surface of its own -, the frame 5.58:1 from it.
LCD_GROUND_DIM = "#8A9058"
LCD_TEXT_DIM = "#1A1D16"

# --- the slot buttons A B C D in the header (Aufgabe 530) ---------------
# Their frame where they are not chosen (B1, Auftraggeber 2026-10-23, on
# Befund B-1 of Bericht 529): BORDER_HI made 1.56:1 on RAISED, below the
# 3:1 WCAG 1.4.11 asks of a control's edge. This makes 3.20:1 on RAISED
# and 3.63:1 on SURFACE (measured) - the guide value of the Auftraggeber's
# adviser, a shade darker than CHECK_BORDER, which edges the tick boxes
# for the same reason. The chosen button keeps the green frame
# (`g1_panel`).
SLOT_BORDER = "#7A7F86"

# --- module fingerprint (Auftrag 17.2) --------------------------------
# Six hues plus two greys, one per module class, drawn in the fixed order
# of modules.classes.CLASS_ORDER. Not hand-picked: searched under three
# constraints and checked with the categorical-palette validator, which
# passes all five computable checks against the list surface (#212427) -
# lightness band, chroma floor, CVD separation (worst adjacent pair ΔE
# 11.0 deutan, target is 8), normal-vision floor (17.9, floor 15), and
# contrast. Across *all* pairs rather than neighbours it reaches ΔE 7.3
# under dichromacy, inside the 6-8 band that is only legal with a second,
# non-colour channel - here the fixed left-to-right band order and the
# tooltip that names every class with its count.
#
# The three constraints:
#
# 1. **No red, no gold, and never louder than either.** Red means
#    "selected" and gold means "title or action"; a strip segment is
#    neither. Every hue keeps at least 40 degrees from the red and 30 from
#    the gold, and - added 2026-08-08 - every chroma stays at or below the
#    accent's. The first version reached chroma 0.198-0.201 against the
#    selected-red's 0.143 and the gold's 0.138, so the data texture was
#    more saturated than the two loudest signals in the window, which is
#    backwards. Two of the six were fully saturated primaries.
# 2. **Utility is grey, not a hue.** Measured over 1200 random patches it
#    is 43.4% of all modules and appears in 99.9% of them - a colour there
#    would be the largest band of nearly every strip while saying nothing.
#    Spending it on grey is also what lets the remaining six pass: seven
#    hues failed the validator outright (worst all-pairs ΔE 0.2).
# 3. **Adjacent pairs are what count.** Because the band order is fixed,
#    only neighbouring classes ever touch. An early search that optimised
#    adjacency alone degenerated to two hues alternating - maximal on the
#    metric, useless as identity - so an all-pairs floor was added to keep
#    the six genuinely distinct.
#
# The muting has a measured price, stated rather than buried: across *all*
# pairs rather than neighbours, dichromatic separation falls from 7.3 to
# 0.4. All-pairs safety was never reachable here - six hues avoiding two
# reserved ones cannot manage it at any saturation - and the fixed band
# order plus the legend in the filter panel are what carry identity
# instead. Neighbours, which are the pairs that actually touch, are
# unaffected: 10.5 against the target of 8.
FINGERPRINT = {
    "oscillator": "#007BA5",
    "filter": "#889D34",
    "envelope": "#C86FA9",
    "lfo": "#00844D",
    "effect": "#00ABA7",
    "sequencer": "#7D89E2",
    "utility": "#767D85",   # deliberately colourless, see 2. above
    # Unresolved type id: dimmer than Utility so the two greys stay apart
    # (1.84:1 between them), but no dimmer than that - at #454A50 it fell to
    # 1.18:1 against the red current row and vanished exactly when a patch
    # was selected to look at.
    "unknown": "#4E545B",
}


def relative_luminance(colour: str) -> float:
    """WCAG 2.x relative luminance of an ``#rrggbb`` string."""
    raw = colour.lstrip("#")
    channels = []
    for i in (0, 2, 4):
        c = int(raw[i : i + 2], 16) / 255
        channels.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = channels
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(a: str, b: str) -> float:
    """WCAG 2.x contrast ratio between two ``#rrggbb`` strings, 1.0 to 21.0."""
    la, lb = relative_luminance(a), relative_luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _oklab(colour: str) -> tuple[float, float, float]:
    raw = colour.lstrip("#")
    channels = []
    for i in (0, 2, 4):
        c = int(raw[i : i + 2], 16) / 255
        channels.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = channels
    l = (0.4122 * r + 0.5363 * g + 0.0514 * b) ** (1 / 3)
    m = (0.2119 * r + 0.6807 * g + 0.1074 * b) ** (1 / 3)
    s = (0.0883 * r + 0.2817 * g + 0.6300 * b) ** (1 / 3)
    return (
        0.2105 * l + 0.7936 * m - 0.0041 * s,
        1.9780 * l - 2.4286 * m + 0.4506 * s,
        0.0259 * l + 0.7828 * m - 0.8087 * s,
    )


def oklab_distance(a: str, b: str) -> float:
    """How far apart two colours look, as a single number.

    Contrast ratio is blind to hue - it rates every grey at about 1.1:1
    against the red current row, which is why the category chip's fill was
    chosen by this measure instead (see CHIP_FILL). The calibration used
    throughout this file: 0.037 is the alternating-row stripe, which is
    plainly visible in the window, and 0.084 is the chip on a selected row.
    """
    return sum((x - y) ** 2 for x, y in zip(_oklab(a), _oklab(b))) ** 0.5


def stylesheet() -> str:
    """Qt style sheet for every standard widget in the window.

    The hand-painted parts - filter pills and the chip delegate - read the
    constants above directly instead, because a QSS rule cannot reach into
    a custom ``paintEvent``.
    """
    return f"""
/* ---- surfaces ---------------------------------------------------- */
QMainWindow, QDialog {{ background: {BASE}; }}
QWidget#headerBar {{
    background: {RAISED};
    border-bottom: 1px solid {BORDER};
}}
QWidget#filterPanel, QWidget#detailPanel {{ background: {SURFACE}; }}
QScrollArea {{ background: {SURFACE}; border: none; }}
QSplitter::handle {{ background: {BASE}; }}
/* The width is NOT set here, and the line that used to try was inert.
   QSplitter lays its handles out from the `handleWidth` property, which
   defaults to QStyle::PM_SplitterWidth (4 with this style); a stylesheet
   `width` on the subcontrol is only consulted by styles that render the
   subcontrol themselves, and this one does not. It said 2px and drew 4px
   for weeks. The real setting is SPLITTER_HANDLE_PX in main_window.py. */

/* ---- type -------------------------------------------------------- */
QLabel {{ color: {TEXT}; background: transparent; }}
/* The brand mark, in the icon's red made readable. Auftraggeber,
   2026-08-13; the round before, it wore BRAND_RED itself at 2.20:1 and
   stood on WCAG 1.4.3's logotype exemption. The exemption was real and
   the mark is still a logotype - it simply turned out that a colour
   exists which is both the brand and legible, and "permitted to be
   unreadable" is a thin reason to keep the other one.

   4.53:1 here, against 5.34:1 for the gold that preceded both. (An
   earlier note in this file put that gold at 6.05:1, which is its figure
   on SURFACE, not on the header bar. Corrected 2026-08-13.)

   The size this threshold was chosen for is measured, not assumed: 20.0px
   at weight 600 - see BRAND_RED_TEXT for why that means 4.5:1 and not 3:1.

   BRAND_RED stays out of the stylesheet entirely from here on. It belongs
   to the drawing, and the one place it used to appear in the window was
   this rule.

   **In two parts since Aufgabe 525** (C1; variant D, Auftraggeber
   2026-10-23), and no longer red: "PatchHamster" light and strong in
   TEXT, "G1" grey and lighter in TEXT_MUTED; the hamster stays behind
   them. Up to 525 the mark was one label, "PatchHamster G1" in
   BRAND_RED_TEXT at 15pt and weight 600. Both parts share one size, so
   the two labels have one height and one baseline (measured: ascent
   24.6px at 700 and at 400).

   Thresholds, at 17pt - 22.7px at 96 dpi, rendered at 23px (measured,
   QFontInfo, offscreen): the name in weight 700 is large text (WCAG:
   18.66px bold), so 3:1 would do - TEXT has 10.29:1. "G1" in weight 400
   is below 24px and owes 4.5:1 - TEXT_MUTED has 5.28:1. */
QLabel#brand {{ color: {TEXT}; font-size: 17pt; font-weight: 700; }}
QLabel#brandSuffix {{ color: {TEXT_MUTED}; font-size: 17pt; font-weight: 400; }}
/* There was a #brandSub rule here for the subtitle beside the mark. The
   subtitle moved into the window title in Auftrag 9 and the label with it,
   so the rule was styling a widget that no longer exists - deleted in
   Auftrag 10 with the text it belonged to. */
/* The live hit count. Prominence comes from size and weight, not from a
   colour: gold already means "title or action" and red means "selected",
   and a number that changes on every click is neither. */
/* Both parts share one size (Auftraggeber, 2026-08-09) - the number was
   15pt against 10pt. Prominence now rests on colour and weight alone,
   which is enough and keeps the two halves reading as one sentence. */
/* Since Aufgabe 529 (B8) the two stand at the top of the right column,
   above the detail panel, and in 10pt: smaller than the 12pt of the
   header, where they stood up to 528, and still a step above the panel's
   own text, which has the system's size (9pt offscreen). TEXT_MUTED has
   5.97:1 on SURFACE. */
QLabel#hitCount {{ color: {TEXT}; font-size: 10pt; font-weight: 600; }}
QLabel#hitTotal {{ color: {TEXT_MUTED}; font-size: 10pt; }}
QFrame#hitBar {{ background: {SURFACE}; border: none; }}
/* A37 (Aufgabe 727): what the toggle "ohne Kategorie" hides, on a line of
   its own below the count, quiet like "von 20 Patches" and on the same
   ground, so the two read as one block. */
QLabel#hitHidden {{ color: {TEXT_MUTED}; font-size: 10pt; background: {SURFACE}; }}
/* The notice strip above the list and the line of the similarity search
   have no rule here since Aufgabe 536: each strip sets its own, by the kind
   of its notice (ui/notice_strip.py, `strip_stylesheet`) - grounds and
   colours from connect_button.py, which this palette cannot import. Up to
   535 the strip was gold on RAISED for every notice; gold is left to its
   buttons (QPushButton#noticeButton below). */
/* The reference table in the package is damaged (Aufgabe 401). Above the
   banner and apart from it, so no other message replaces it. Bold
   full-strength text like a refused setting (`errorText`) - something is
   wrong, and its presence is the signal; never red, for the same reason
   as there. */
QLabel#referenceWarning {{
    color: {TEXT};
    font-weight: bold;
    background: {RAISED};
    border-bottom: 1px solid {BORDER};
    padding: 7px 14px;
}}
/* --- the detail panel is quiet, and its tabs say which one is open ---
   Auftraggeber, 2026-08-13, revising the change of the same morning. The
   detail panel's title and headings had taken SELECTED; the measurement
   said 3.17:1 on SURFACE where normal text wants 4.5:1, and the render
   said it competed with the selected row a few pixels to the left. They
   now take the colour the filter panel's own headings have always used -
   TEXT_MUTED, 5.97:1, which clears the threshold for every size here.

   The buttons went back to the general button rule below; the four
   overrides that carried them are gone rather than rewritten. */
QLabel#sectionHeading {{ color: {TEXT_MUTED}; font-weight: 600; }}
/* The name of the patch since Aufgabe 569 (decision E-6 of 2026-10-28):
   large, bold and in the text colour, 11.65:1 - up to 568 TEXT_MUTED. */
QLabel#detailTitle {{ color: {TEXT}; }}

/* The tabs. Auftrag Abschnitt 22 deliberately left them alone because
   exactly one is always active, and that IS a selection - the one place
   in this window where the word means what it says.

   Measured before touching them: Fusion's own cue is a background 0.027
   OKLab away from an inactive tab, which is BELOW the 0.037 of the
   alternating-row stripe this file calibrates against. It was already
   nearly invisible; with one neutral colour for all three labels it would
   have been gone. So the cue is made explicit, and made twice over, the
   way the pills and the tags are: weight AND a rule underneath.

   SELECTED for the rule, not the action red that then existed: a tab is
   selected, not an action, and this is the vocabulary the rest of the
   window already speaks. (That action red was deleted in Auftrag 8; the
   reasoning is kept because it is why this rule is not gold either.) The
   text stays neutral in all three states, so the colour never carries the
   distinction on its own. */
QTabWidget::pane {{
    border: none;
    border-top: 1px solid {BORDER};
}}
/* Not selected: nothing but its label. Selected: bold, with a rule
   underneath. Auftraggeber, 2026-08-13 - back to the state of Auftrag 3,
   after the outline-and-fill of Auftrag 4 was tried and withdrawn.

   TWO INDEPENDENT CUES REMAIN THE POINT: weight and the rule. Either
   alone tells the three apart, and both survive greyscale, so the colour
   never carries the distinction on its own.

   Measured before any of this was built: Fusion's own cue was 0.027
   OKLab, BELOW the 0.037 of the alternating-row stripe this file
   calibrates against. There was effectively nothing there to keep. The
   rule underneath measures 0.375, and 3.62:1 against what surrounds it -
   a line is a non-text element, so 1.4.11's 3:1 is its threshold. */
QTabBar::tab {{
    background: transparent;
    color: {TEXT_MUTED};
    padding: 5px 12px;
    margin-right: 2px;
    border: none;
    /* Transparent rather than absent, so selecting a tab does not move
       the text by two pixels. */
    border-bottom: 2px solid transparent;
}}
QTabBar::tab:hover {{ background: {CONTROL}; }}
QTabBar::tab:selected {{
    font-weight: 700;
    border-bottom: 2px solid {SELECTED};
}}
/* A tab bar greyed out: grey, and so is the line below the tab on show -
   the red would say chosen (Bericht 568, GZ-6). Written for the tabs of the
   detail panel without a patch (Aufgabe 569, E-8), which are gone since
   Aufgabe 570 (B7); kept for any tab bar that is greyed out. */
QTabBar::tab:disabled {{ color: {TEXT_DIM}; }}
QTabBar::tab:selected:disabled {{ border-bottom: 2px solid {BORDER}; }}
/* The tabs of the column browser (ui/browser.py, Aufgabe 499): the line
   alone, in normal type - decision of the Auftraggeber of 2026-10-19 (V5:
   "die Schrift nie fett", the line 2 px). The tab on show keeps the full
   text colour beside the muted ones. */
QTabBar#browserTabs::tab:selected {{
    font-weight: 400;
    color: {TEXT};
}}

QLabel#mutedText {{ color: {TEXT_MUTED}; }}
/* "Selbst zuordnen" since Aufgabe 565 (B1, B2): the small label above each
   field in the muted colour of a heading, and the sentence above the one
   button - whom it applies to - in the weight of a heading, so that it is
   read before the button is pressed. */
QLabel#fieldLabel {{ color: {TEXT_MUTED}; }}
QLabel#assignTarget {{ font-weight: 600; }}
/* "Selbst zuordnen" since Aufgabe 569 (decision E-1 of 2026-10-28): a quiet
   ground of its own with a frame - ROW_ALT, the tint of the list's stripes,
   and BORDER; no red and no blue, which mean action and tag here. Measured
   for Entwurf K of Bericht 568 (C2): the ground alone 1.06:1 against
   SURFACE, so the frame is what separates it; on it TEXT 11.02:1,
   TEXT_MUTED 5.65:1, TEXT_DIM 3.07:1 (grey controls only). The heading in
   the text colour, bold (`DetailPanel._add_editor`); the second line of
   "Gilt für" and the sentence during a run muted (E-2, F-3 of Aufgabe 569;
   B3 of 570). */
QFrame#assignBlock {{
    background: {ROW_ALT};
    border: 1px solid {BORDER};
    border-radius: 6px;
}}
QFrame#assignBlock QLabel {{ background: transparent; }}
QLabel#assignHeading {{ color: {TEXT}; }}
QLabel#assignTargetHow, QLabel#assignNote {{ color: {TEXT_MUTED}; }}
/* Below the name (E-6): the names of the table and what stands beside a
   box in the muted colour of a label, 5.97:1 on SURFACE; the author in the
   text colour. Up to Aufgabe 569 also the line below the name, the
   placeholders without a patch and the legend (B7, B8, B9 of 570). */
QLabel#tableLabel, QLabel#chipSource, QLabel#undeterminedHint {{ color: {TEXT_MUTED}; }}
QLabel#authorText {{ color: {TEXT}; }}
/* The boxes of the table (ui/detail.Chip) in the colours of the list's
   chips (ui/delegates.py): a category grey and round, an own category in
   its own tint, a tag - and the author by hand, as up to 568 - blue and
   square; dashed and without a fill what holds no category or was
   replaced by one made by hand. The own category's ring is 1 px here, 1.5
   in the list: a stylesheet border knows no half pixel. */
QFrame#categoryChip {{
    background: {CHIP_FILL}; border: 1px solid {CHIP_BORDER}; border-radius: 9px;
}}
QFrame#categoryChip QLabel {{ color: {CHIP_TEXT}; background: transparent; }}
QFrame#ownChip {{
    background: {OWN_CHIP_FILL}; border: 1px solid {OWN_CHIP_BORDER}; border-radius: 9px;
}}
QFrame#ownChip QLabel {{ color: {OWN_CHIP_TEXT}; background: transparent; }}
QFrame#hiddenAssignment, QFrame#undeterminedChip {{
    background: transparent; border: 1px dashed {UNDETERMINED_BORDER}; border-radius: 9px;
}}
QFrame#hiddenAssignment QLabel {{ color: {TEXT_MUTED}; background: transparent; }}
QFrame#undeterminedChip QLabel {{
    color: {UNDETERMINED_TEXT}; background: transparent; font-style: italic;
}}
QFrame#tagChip, QFrame#authorByHand {{
    background: {TAG_FILL}; border: 1px solid {TAG_BORDER}; border-radius: 3px;
}}
QFrame#tagChip QLabel, QFrame#authorByHand QLabel {{ color: {TAG_TEXT}; background: transparent; }}
/* The × in a box: no frame of its own, the box is the frame; red when the
   pointer is on it, gold with the focus, as the × beside the boxes up to
   Aufgabe 568 (QPushButton#removeButton below). "↶" in the box of a removed
   automatic category the same (Aufgabe 597). */
QFrame#categoryChip QPushButton#removeButton, QFrame#ownChip QPushButton#removeButton,
QFrame#tagChip QPushButton#removeButton, QFrame#authorByHand QPushButton#removeButton,
QFrame#hiddenAssignment QPushButton#unrejectButton {{
    background: transparent; color: {TEXT_MUTED}; border: 1px solid transparent;
    border-radius: 8px; padding: 0px; font-size: 10pt;
}}
QFrame#categoryChip QPushButton#removeButton:hover, QFrame#ownChip QPushButton#removeButton:hover,
QFrame#tagChip QPushButton#removeButton:hover,
QFrame#authorByHand QPushButton#removeButton:hover,
QFrame#hiddenAssignment QPushButton#unrejectButton:hover {{
    color: {SELECTED_TEXT}; background: {SELECTED}; border-color: {SELECTED};
}}
/* Greyed while a run reads the folders, as every disabled button (Aufgabe
   602, E2): the rule above has two ids and beat `QPushButton:disabled`, so up
   to 601 a locked × looked like a free one (Bericht 601, BF-2). "↶" the same
   since Aufgabe 604 (E6; Bericht 602, BF-2 and F-1): up to 603 it stayed
   bright when locked. */
QFrame#categoryChip QPushButton#removeButton:disabled,
QFrame#ownChip QPushButton#removeButton:disabled,
QFrame#tagChip QPushButton#removeButton:disabled,
QFrame#authorByHand QPushButton#removeButton:disabled,
QFrame#hiddenAssignment QPushButton#unrejectButton:disabled {{ color: {TEXT_DIM}; }}
QFrame#categoryChip QPushButton#removeButton:focus, QFrame#ownChip QPushButton#removeButton:focus,
QFrame#tagChip QPushButton#removeButton:focus,
QFrame#authorByHand QPushButton#removeButton:focus,
QFrame#hiddenAssignment QPushButton#unrejectButton:focus {{ border-color: {ACCENT}; }}
/* "Ähnliche suchen" below the name has no rule of its own since Aufgabe
   570 (B8): a button like every other, with the red outline. In 569 a flat
   grey link (E-6). */
/* Die Standkennung unten im Einstellungsdialog (Aufgabe 52). Eigener
   Name statt `mutedText`, weil ein Test sie finden muss, und gleiche
   Farbe, weil sie dasselbe ist: eine Auskunft, keine Beschriftung. */
QLabel#buildInfo {{ color: {TEXT_MUTED}; }}
/* A QSS `color` beats the palette, so disabled widgets need saying twice -
   here and in the QPalette in cli/gui.py - or they stay fully bright. */
QLabel:disabled, QCheckBox:disabled, QLineEdit:disabled,
QPushButton:disabled, QGroupBox:disabled {{ color: {TEXT_DIM}; }}
QPushButton:disabled {{ border-color: {BORDER}; }}

/* The small "remove this hand-made assignment" button. Its own rule
   because the ordinary button padding of 12px leaves no room for a single
   character in a 22px-wide button - the glyph simply vanished. */
/* A button that is a glyph rather than a labelled action, and it keeps
   its quiet design. It already had a rule that set no background, so the
   filled-button change of 2026-08-13 reached through and painted it red
   - like the gear in the header, which had a rule here until the menu
   bar took its place (Aufgabe 450). Caught in the render, not by a test.
   The "x" carries its own red meaning on hover - "this deletes" - which
   a permanently red fill would flatten. */
QPushButton#removeButton {{
    background: transparent;
    color: {TEXT_MUTED};
    border: 1px solid {BORDER};
    padding: 0px;
    font-size: 13pt;
}}

QLineEdit#exportFolder {{ color: {TEXT_MUTED}; }}

QPushButton#removeButton:hover {{
    color: {SELECTED_TEXT};
    background: {SELECTED};
    border-color: {SELECTED};
}}

/* ---- grouping ---------------------------------------------------- */
QGroupBox {{
    color: {TEXT_MUTED};
    border: 1px solid {BORDER};
    border-radius: 6px;
    margin-top: 9px;
    padding-top: 6px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 8px;
    padding: 0 4px;
    background: {SURFACE};
}}
/* The settings dialog's group titles used to be red here, scoped by object
   name so the filter panel's own titles stayed grey. Auftraggeber,
   2026-08-13: headings are grey everywhere now, so the two agree and the
   rule that separated them is gone rather than rewritten - QGroupBox above
   already says TEXT_MUTED, measured 5.97:1 on SURFACE. `settingsGroup` is
   still set in the dialog; it costs nothing and the next rule that needs
   to tell those boxes apart has its handle ready. */

/* ---- input ------------------------------------------------------- */
QLineEdit {{
    background: {CONTROL};
    color: {TEXT};
    border: 1px solid {BORDER_HI};
    border-radius: 5px;
    padding: 4px 7px;
    selection-background-color: {SELECTED};
    selection-color: {SELECTED_TEXT};
}}
QLineEdit:focus {{ border-color: {ACCENT}; }}
QLineEdit#headerSearch {{ background: {SURFACE}; border-color: {BORDER}; }}
QLineEdit#headerSearch:focus {{ border-color: {ACCENT}; }}

/* There was a #slotBox rule here for the slot list in the header. The
   list gave way to the G1 panel in Aufgabe 528 - the display and the slot
   buttons, see QPushButton#slotButton and ui/g1_panel.py -, so the rule
   was styling a widget that no longer exists. */

/* The three drop-downs of "Von Hand zuordnen" in the detail panel
   (ui/detail.py, `Chooser`; Aufgabe 445). Fusion opens a drop-down like a
   menu, in its whole length, and `maxVisibleItems` is not asked: 28
   Begriffe below Instrumente opened 727 px high and reached 28 px below
   the window (measured, Bericht 438, B14). This one property makes the
   open field a list that shows the rows it is told to and scrolls for the
   rest. Nothing else is set here - the closed field is drawn as before -
   and it is scoped to these three: the language box of the settings is
   short and stays as it is, as the slot box in the header did up to
   Aufgabe 527. */
QComboBox#categoryChooser, QComboBox#termChooser, QComboBox#tagChooser {{
    combobox-popup: 0;
}}
/* The frame at the cell "ohne Kategorie" (Aufgabe 567, ui/cell_assign.py):
   its two drop-downs as the three above. The frame itself lies over the
   list, so a ground of its own, RAISED as the group boxes, and the outline
   of a field with the focus - it is an editor of that cell. */
QComboBox#cellCategoryChooser, QComboBox#cellTermField {{
    combobox-popup: 0;
}}
QFrame#cellAssign {{
    background: {RAISED};
    border: 1px solid {ACCENT};
    border-radius: 5px;
}}

/* Collapsible section header. Plain text with an arrow, never a checkbox:
   a tick here would read as "switch this filter off" (see ui/collapsible).
   Up to Aufgabe 568 the header of the folder's section below "Selbst
   zuordnen" looked the same (`folderToggle`; gone with that way, E-5). */
QToolButton#collapsibleHeader {{
    color: {TEXT_MUTED};
    background: transparent;
    border: none;
    padding: 3px 2px;
    font-weight: 600;
    text-align: left;
}}
QToolButton#collapsibleHeader:hover {{ color: {TEXT}; }}

/* Outlined at rest, filled once you reach for it. Auftraggeber,
   2026-08-13, replacing the always-filled button of Auftrag 4 - which had
   replaced the ACTION-red outline of Abschnitt 22. What survives from all
   three rounds is that red means action here, and that a button at rest
   does not shout.

   THE LABEL IS TEXT, NOT SELECTED, and the instruction did not settle
   that. Measured: SELECTED as a label reaches 3.17:1 on SURFACE and
   2.80:1 in the header bar, where text wants 4.5:1 - it fails on every
   background this window has. TEXT manages 10.29:1 at worst. So the red
   is the outline and the label stays ordinary.

   Measured, every state:
     rest      outline SELECTED    3.17 / 3.38 / 3.62:1 on SURFACE,
                                   SUNKEN, BASE - and 2.80:1 on RAISED
               label TEXT          10.29:1 at worst
     hover     white on SELECTED   4.62:1
     pressed   near-white on SELECTED_ROW   9.21:1
     disabled  TEXT_DIM on transparent      3.24:1 (inactive controls are
               exempt from WCAG 1.4.3)

   THE ONE SHORTFALL IS NOW WORSE THAN IT WAS, and it is the same number:
   2.80:1 on RAISED, the header bar where "Auswahl exportieren" sits. When
   the button was filled, the whole area separated it from its background
   and the outline was decoration. Outlined, the border IS the boundary,
   and 1.4.11 asks 3:1 of it. A SELECTED_RING outline reaches 6.65:1
   there; one rule would do it, and it was not taken because nobody asked
   for a second border colour.

   CLOSED 2026-08-13 (Auftrag 8) for the one button it actually reached:
   see QPushButton#exportButton below. The 2.80:1 above still describes
   what SELECTED does on RAISED - that arithmetic did not change - but no
   button wears it there any more. */
QPushButton {{
    background: transparent;
    color: {TEXT};
    border: 1px solid {SELECTED};
    border-radius: 5px;
    padding: 5px 12px;
}}
QPushButton:hover {{
    background: {SELECTED};
    color: {SELECTED_TEXT};
}}
QPushButton:pressed {{
    background: {SELECTED_ROW};
    border-color: {SELECTED_ROW};
    color: {SELECTED_ROW_TEXT};
}}
QPushButton:disabled {{
    background: transparent;
    border-color: {BORDER};
    color: {TEXT_DIM};
}}
/* Keyboard focus is gold everywhere in this window (Abschnitt 22), and a
   button now carries a red border of its own - the two would otherwise
   sit on the same pixels. The focused button therefore SWAPS its border
   to gold rather than gaining a second line: one outline, and its colour
   says which state it is in. The two are 0.210 OKLab apart and differ in
   hue by 63 degrees, so the swap is unmistakable - which is exactly the
   distance that made gold the brand colour and red the signal one. */
QPushButton:focus {{
    border-color: {ACCENT};
}}
/* In a question the default is gold as well, and not only while it has
   the focus (decision of the Auftraggeber of 2026-10-18, Aufgabe 496,
   1 (b): the safe button is marked as the default). Since then the default
   of a question that writes is the one button there that can take the
   focus (`ui/safe_answer.make_safe`), so the two marks fall on the same
   button; this one also holds while the question is not the active
   window - at the real program "Abbrechen" was not marked (B1). */
QMessageBox QPushButton:default {{
    border-color: {ACCENT};
}}

/* The one button that sits on RAISED, and the reason it needs its own
   line. Auftraggeber, 2026-08-13, closing the gap Auftrag 5 recorded and
   left open.

   The rule above is written for SURFACE, SUNKEN and BASE, where a
   SELECTED outline clears 1.4.11's 3:1 (3.17 / 3.38 / 3.62:1). The header
   bar is lighter than all three, and there the same outline manages only
   2.80:1 - the border IS the button's boundary now that buttons are not
   filled at rest, so falling short of 3:1 is a real miss, not a nicety.

   SELECTED_RING rather than a lifted SELECTED: SELECTED cannot move,
   because the white text on a selected pill is what caps it (see
   test_selected_red_survives_the_dark_background). SELECTED_RING is
   already in the palette, already means "red, but lighter", and reaches
   6.65:1 here - more than twice what is needed, which is what one wants
   from a fix that has to survive a later change to RAISED.

   DELIBERATELY NARROW: this is scoped to the one button on RAISED rather
   than applied to buttons generally. Everywhere else the darker SELECTED
   is the better neighbour, sitting closer to the pills and chips it
   shares a panel with; swapping the whole palette to the ring would fix
   nothing and lighten forty controls that were already correct.

   THE STATES HAVE TO BE RESTATED, and this is not boilerplate - the first
   attempt at this rule left them out and the render showed why. Qt follows
   CSS specificity, where an id selector outranks a pseudo-class no matter
   what order the rules appear in. So a bare `#exportButton` beat
   `QPushButton:focus`, `:pressed` and `:disabled` all three, and this one
   button lost its gold focus ring, its pressed fill outline and its greyed
   border - a fix for a 2.80:1 border that silently broke a 0.210-OKLab
   focus cue. Each state below therefore says again what it inherits
   everywhere else; the values are copies of the rule above on purpose. */
QPushButton#exportButton {{
    border-color: {SELECTED_RING};
}}
QPushButton#exportButton:pressed {{ border-color: {SELECTED_ROW}; }}
QPushButton#exportButton:focus {{ border-color: {ACCENT}; }}
QPushButton#exportButton:disabled {{ border-color: {BORDER}; }}
/* The button of a notice (Aufgabe 536, B2: gold only on the buttons of
   the strip) - on RAISED, FAILED_FILL and READY_FILL alike. Gold label and
   outline: 5.34 / 5.96 / 5.44:1 on the three grounds (Bericht 536). Under
   the mouse filled gold with BASE, 6.91:1. **The focus fills it with
   CONTROL** (ACCENT on it 5.10:1), because its outline is gold already and
   the swap to gold that marks the focus everywhere else would change
   nothing (a setting of Aufgabe 536). Disabled - "Noch einmal senden"
   while a patch is on its way - as every disabled button. The states are
   restated for the reason the export button's are. */
QPushButton#noticeButton {{
    background: transparent;
    color: {ACCENT};
    border-color: {ACCENT};
}}
QPushButton#noticeButton:hover {{ background: {ACCENT}; color: {BASE}; }}
QPushButton#noticeButton:pressed {{ background: {CONTROL}; color: {ACCENT};
                                    border-color: {ACCENT}; }}
QPushButton#noticeButton:focus {{ background: {CONTROL}; border-color: {ACCENT}; }}
QPushButton#noticeButton:disabled {{ background: transparent; color: {TEXT_DIM};
                                     border-color: {BORDER}; }}
/* The cross of a notice: no outline at rest, TEXT_MUTED (5.28 / 5.89 /
   5.37:1 on the three grounds), TEXT under the mouse, the gold outline of
   the focus as everywhere. */
QPushButton#noticeClose {{
    background: transparent;
    color: {TEXT_MUTED};
    border: 1px solid transparent;
    padding: 0px;
    font-size: 13pt;
}}
QPushButton#noticeClose:hover {{ color: {TEXT}; background: transparent; }}
QPushButton#noticeClose:pressed {{ color: {TEXT}; background: transparent;
                                   border-color: transparent; }}
QPushButton#noticeClose:focus {{ border-color: {ACCENT}; }}
/* There was a #slotButton rule here for the slot buttons A B C D, with
   the export button's ring (Aufgabe 528). Since Aufgabe 529 (B5) their
   frame is neutral and the chosen one's green, the connect button's
   READY, which lives in connect_button.py and not in this palette - so
   the rule moved to ui/g1_panel.py (`slot_button_stylesheet`), beside
   the display's. */

/* A ticked box is a selection, so it is red - the same word the pills
   speak. Two cues as always: the fill and the tick itself. */
/* A refused setting, shown beside the field that refused it. NOT red:
   red means "selected" everywhere in this application and nowhere else,
   and a dialog is the last place to start a second meaning for it. Full
   strength text plus bold weight, against the muted grey of every other
   line in that box - it appears only when something is wrong, so its
   presence is the signal and the weight makes it read first. */
QLabel#errorText {{ color: {TEXT}; font-weight: bold; }}

QCheckBox {{ color: {TEXT}; spacing: 7px; background: transparent; }}
QCheckBox::indicator {{
    width: 14px; height: 14px;
    border: 1px solid {CHECK_BORDER};
    border-radius: 3px;
    background: {CONTROL};
}}
QCheckBox::indicator:hover {{ border-color: {SELECTED_RING}; }}
QCheckBox::indicator:checked {{
    background: {SELECTED};
    border-color: {SELECTED};
    image: url("{_CHECK_ICON.as_posix()}");
}}
/* "Auch Patches ohne Kategorie zeigen" under the column browser, while it
   has no say (ui/main_window.py, `_apply_filter`): greyed in its box too,
   not only in its wording (decision P5 of 2026-10-13, Aufgabe 448). Up to
   then the wording went to TEXT_DIM and the box stayed as it was - red
   with a white tick, the loudest thing in a row that was switched off
   (Bericht 447, B5). The tick stays in sight, pale: the toggle keeps its
   state while it is greyed and counts again afterwards, so whether it is
   on is still to be read. BORDER_HI for the outline and the fill - the
   outline of a box nobody needs to find just now -, the tick in
   TEXT_MUTED (assets/check_dim.svg).

   By object name: every other tick box that is greyed out - "Exportziel"
   in the dialog of a read folder - looks as it did. Nobody decided about
   those. */
QCheckBox#undeterminedToggle::indicator:disabled {{
    border-color: {BORDER_HI};
    background: {CONTROL};
}}
QCheckBox#undeterminedToggle::indicator:checked:disabled {{
    background: {BORDER_HI};
    border-color: {BORDER_HI};
    image: url("{_CHECK_ICON_DIM.as_posix()}");
}}

/* The list's own tick boxes. A separate rule because they are NOT
   QCheckBox widgets: an item view paints PE_IndicatorItemViewItemCheck
   through the style, so the rule above never reached them and they fell
   back to the base style - which draws them DARKER than the row, measured
   at 1.09:1, i.e. invisible. Found by the Auftraggeber, then measured. */
QTableView::indicator {{
    width: 14px; height: 14px;
    border: 1px solid {CHECK_BORDER};
    border-radius: 3px;
    background: {CONTROL};
}}
QTableView::indicator:hover {{ border-color: {SELECTED_RING}; }}
QTableView::indicator:checked {{
    background: {SELECTED};
    border-color: {SELECTED};
    image: url("{_CHECK_ICON.as_posix()}");
}}

/* ---- column browser ---------------------------------------------- */
/* The two lists of the filter panel's browser (ui/browser.py): the same
   ground as the result list, so CHECK_BORDER - measured against that -
   holds for their empty tick boxes too. The rows are painted by hand. */
QListWidget#browserColumn {{
    background: {SUNKEN};
    border: none;
    outline: none;
}}

/* ---- result list ------------------------------------------------- */
QTableView {{
    background: {SUNKEN};
    alternate-background-color: {ROW_ALT};
    color: {TEXT};
    border: none;
    gridline-color: transparent;
    selection-background-color: {SELECTED_ROW};
    selection-color: {SELECTED_ROW_TEXT};
    outline: none;
}}
QTableView::item {{ padding-left: 4px; border: none; }}
QHeaderView {{ background: {RAISED}; }}
QHeaderView::section {{
    background: {RAISED};
    color: {TEXT_MUTED};
    border: none;
    border-bottom: 1px solid {BORDER};
    border-right: 1px solid {BORDER};
    padding: 5px 6px;
    font-weight: 600;
}}
QHeaderView::section:hover {{ color: {TEXT}; }}
QTableCornerButton::section {{ background: {RAISED}; border: none; }}

/* ---- chrome ------------------------------------------------------ */
QStatusBar {{ background: {RAISED}; color: {TEXT_MUTED}; border-top: 1px solid {BORDER}; }}
QStatusBar::item {{ border: none; }}
QToolTip {{
    background: {RAISED};
    color: {TEXT};
    border: 1px solid {BORDER_HI};
    padding: 3px 6px;
}}

QScrollBar:vertical {{ background: transparent; width: 11px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 11px; margin: 0; }}
QScrollBar::handle {{ background: {SCROLL_HANDLE}; border-radius: 5px; min-height: 28px; min-width: 28px; }}
QScrollBar::handle:hover {{ background: {TEXT_MUTED}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
"""
