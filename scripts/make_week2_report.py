"""Generates the Week 2 report (tracking, audio, fusion) as a PDF for the supervisor."""

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image, SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

INK = colors.HexColor("#1f2937")
MUTED = colors.HexColor("#6b7280")
ACCENT = colors.HexColor("#2f5d50")
LINE = colors.HexColor("#d9dde1")
PALE = colors.HexColor("#f4f5f6")

styles = getSampleStyleSheet()

title_style = ParagraphStyle(
    "TitleCustom", parent=styles["Title"], fontName="Helvetica-Bold",
    fontSize=20, textColor=INK, spaceAfter=2, leading=24,
)
subtitle_style = ParagraphStyle(
    "SubtitleCustom", parent=styles["Normal"], fontName="Helvetica",
    fontSize=11, textColor=MUTED, spaceAfter=12,
)
h1 = ParagraphStyle(
    "H1", parent=styles["Heading1"], fontName="Helvetica-Bold",
    fontSize=13.5, textColor=ACCENT, spaceBefore=10, spaceAfter=5, keepWithNext=1,
)
h2 = ParagraphStyle(
    "H2", parent=styles["Heading2"], fontName="Helvetica-Bold",
    fontSize=11, textColor=INK, spaceBefore=7, spaceAfter=3,
)
body = ParagraphStyle(
    "Body", parent=styles["Normal"], fontName="Helvetica",
    fontSize=9.7, textColor=INK, leading=13.5,
)
bullet_style = ParagraphStyle(
    "Bullet", parent=body, leftIndent=12, firstLineIndent=-12, spaceAfter=3,
    bulletFontName="Helvetica", bulletIndent=0,
)
result_style = ParagraphStyle(
    "Result", parent=body, fontName="Helvetica-Bold", fontSize=9.5, textColor=ACCENT,
)

def bullets(items):
    flow = [Paragraph(f"•&nbsp;&nbsp;{t}", bullet_style) for t in items]
    flow.append(Spacer(1, 4))
    return flow

def make_table(header, rows, col_widths):
    data = [header] + rows
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.6),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ("GRID", (0, 0), (-1, -1), 0.5, LINE),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t

SHOT_W = 14.5 * cm
SHOT_H = SHOT_W * ImageReader("data/results/week2_dashboard.png").getSize()[1] / ImageReader(
    "data/results/week2_dashboard.png").getSize()[0]

doc = SimpleDocTemplate(
    "Week 2 Report.pdf", pagesize=A4,
    topMargin=1.4 * cm, bottomMargin=1.3 * cm, leftMargin=2 * cm, rightMargin=2 * cm,
    title="Week 2 Report",
)
P = lambda t: Paragraph(t, body)
story = [
    Paragraph("Week Two Report", title_style),
    Paragraph("AI Based Biodiversity Monitoring Using Video Analysis • tracking, audio branch and fusion", subtitle_style),
    P("Week 1 delivered species detection on video. Week 2 added the remaining parts of the base paper "
      "(Velpula et al. 2026): tracking, the YAMNet audio branch and the fusion layer. They now run as one "
      "pipeline that turns a video with sound into alerts with four priority levels. A first backend and "
      "dashboard, planned for Week 3, also work locally."),

    Paragraph("Main Results", h1),
    make_table(["Part", "Measure", "Result"], [
        ["Tracking", "Wrong alerts on the 14 test clips", "26 to 9"],
        ["Tracking", "Label changes on the same animal", "163 to 6"],
        ["Threat sounds", "Recall on held-out sounds (46 clips)", "78% (95% interval 64-88%)"],
        ["Threat sounds", "False alarms, held-out background (95 clips)", "6% (3-13%)"],
        ["Species calls", "Peafowl / jackal / boar, balanced accuracy", "72% (pretrained YAMNet: 47%)"],
        ["Fusion", "Person + threat sound raised to CRITICAL", "91% of 120 tuning sounds"],
    ], [3.0 * cm, 7.6 * cm, 5.6 * cm]),

    Paragraph("Tracking", h1),
    P("ByteTrack gives each animal and person an ID, and the label is a vote over the whole track. An alert "
      "needs five detections, so one wrong frame no longer raises one. Track counts are an upper bound for the "
      "number of animals, because a track breaks when animals cross or the camera cuts."),

    Paragraph("Audio Branch", h1),
    P("YAMNet's 521 sound classes are grouped into threat, human, animal and background. Wind was first heard "
      "as a vehicle, so the threat rule asks for a specific vehicle or tool class and for two consecutive frames."),
    Spacer(1, 4),
    make_table(["Threat rule", "Tuning clips", "Held-out clips"], [
        ["Threat recall", "91% (120)", "78% (46)"],
        ["False alarms: human sounds", "3% (120)", "1% (96)"],
        ["False alarms: other animals", "1% (180)", "0% (85)"],
        ["False alarms: background", "4% (160)", "6% (95)"],
    ], [6.4 * cm, 4.9 * cm, 4.9 * cm]),
    Spacer(1, 4),
    P("The held-out clips were not used to choose the rule and are the fairer estimate. They contain a different "
      "mix of threats (mostly car horns and engines, and only two helicopters, which were both missed), so "
      "part of the drop may come from that mix. There is no gunshot test data."),

    Paragraph("Fusion and Alert Levels", h1),
    make_table(["Level", "When (video and sound at most 5 s apart)"], [
        ["CRITICAL", "Person seen and threat sound heard"],
        ["HIGH", "Person seen, or priority species seen and threat sound heard"],
        ["MEDIUM", "Threat sound with nobody in view, or priority species seen"],
        ["LOW", "Any other animal seen"],
    ], [3.0 * cm, 13.2 * cm]),
    Spacer(1, 4),
    *bullets([
        "Sound does not name animals. A first version did, and called a nilgai and a spotted hyena peafowl. "
        "Calls are now shown only as a hint.",
        "On the clips' own sound, fusion changed the alerts of 2 of 14 clips. One was right (leopard and vehicle). "
        "One was wrong: a stork detected as a person, next to a safari vehicle, became CRITICAL.",
        "Most test clips have no useful sound, so the 91% above comes from replaying one clip with 120 threat "
        "recordings, not from field video.",
    ]),

    Paragraph("Dashboard (early Week 3 work)", h1),
    P("The dashboard receives alerts live and jumps to the moment in the video. The CRITICAL alert below is from "
      "a <b>staged</b> clip: a chainsaw recording was mixed into the hiking video. YAMNet labels it only as \"Vehicle\": the system detects that a threat "
      "sound is present, but the name of the sound is not reliable."),
    Spacer(1, 6),
    Image("data/results/week2_dashboard.png", width=SHOT_W, height=SHOT_H),

    Paragraph("Limitations", h1),
    *bullets([
        "The species model still confuses similar animals (impala as nilgai). This needs more training data.",
        "Night performance is measured only on synthetic infrared images (recall 0.59).",
        "Only three of the eight species have enough call recordings.",
        "Any vehicle counts as a threat, so tourist and ranger vehicles will raise alerts.",
    ]),
    Paragraph("Next Steps", h1),
    *bullets([
        "Firebase Firestore storage and EmailJS notifications.",
        "Behaviour labels, migration map and deployment.",
        "Manual review of the training boxes, and real infrared and Pakistani field footage.",
    ]),
]

doc.build(story)
print("Wrote Week 2 Report.pdf")
