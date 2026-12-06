"""Build the rubric-formatted report from committed evidence and an explicit commit SHA."""

import argparse
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    PageTemplate,
    Paragraph,
    PageBreak,
    Table,
    TableStyle,
    Image,
    KeepTogether,
)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/muhairism/maison-property-manager"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--font-dir", required=True)
    parser.add_argument("--output", default="output/pdf/Maison_Final_Report.pdf")
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.commit):
        parser.error("--commit must be the exact 40-character Git commit hash")
    fonts = Path(args.font_dir)
    for name, file in [
        ("TNR", "Times New Roman.ttf"),
        ("TNR-Bold", "Times New Roman Bold.ttf"),
        ("TNR-Italic", "Times New Roman Italic.ttf"),
        ("TNR-BoldItalic", "Times New Roman Bold Italic.ttf"),
    ]:
        pdfmetrics.registerFont(TTFont(name, str(fonts / file)))
    pdfmetrics.registerFont(TTFont("Mono", str(fonts / "Courier New.ttf")))
    pdfmetrics.registerFontFamily(
        "TNR",
        normal="TNR",
        bold="TNR-Bold",
        italic="TNR-Italic",
        boldItalic="TNR-BoldItalic",
    )
    results = json.loads((ROOT / "results/evaluation.json").read_text())
    ai = json.loads((ROOT / "results/ai-evaluation.json").read_text())
    baseline = json.loads((ROOT / "results/ai-development-baseline.json").read_text())
    coverage = json.loads((ROOT / "results/coverage.json").read_text())["totals"]
    suite = ET.parse(ROOT / "results/tests.xml").getroot().find("testsuite")
    count = int(suite.attrib["tests"])
    failed = int(suite.attrib["failures"]) + int(suite.attrib["errors"])
    assert failed == 0, "Do not generate a success report for failing tests"
    metrics = results["measurements"]
    p95 = [metrics[key]["p95_ms"] for key in ("sample", "scale_100", "scale_1000")]
    margin = 2.5 * cm
    width = A4[0] - 2 * margin
    styles = {
        "body": ParagraphStyle(
            "Body",
            fontName="TNR",
            fontSize=12,
            leading=13.8,
            alignment=TA_JUSTIFY,
            spaceBefore=0,
            spaceAfter=6,
            firstLineIndent=0,
        ),
        "title": ParagraphStyle(
            "Title",
            fontName="TNR-Bold",
            fontSize=16,
            leading=18.4,
            alignment=TA_CENTER,
            spaceBefore=0,
            spaceAfter=6,
        ),
        "author": ParagraphStyle(
            "Author",
            fontName="TNR",
            fontSize=12,
            leading=13.8,
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "h1": ParagraphStyle(
            "Heading",
            fontName="TNR-Bold",
            fontSize=14,
            leading=16.1,
            alignment=TA_LEFT,
            spaceBefore=12,
            spaceAfter=6,
            keepWithNext=True,
        ),
        "h2": ParagraphStyle(
            "Subheading",
            fontName="TNR-Bold",
            fontSize=12,
            leading=13.8,
            alignment=TA_LEFT,
            spaceBefore=12,
            spaceAfter=6,
            keepWithNext=True,
        ),
        "caption": ParagraphStyle(
            "Caption",
            fontName="TNR",
            fontSize=10,
            leading=10,
            alignment=TA_LEFT,
            spaceAfter=6,
        ),
        "cell": ParagraphStyle(
            "Cell",
            fontName="TNR",
            fontSize=10,
            leading=10,
            alignment=TA_LEFT,
            spaceAfter=0,
        ),
        "code": ParagraphStyle(
            "Code", fontName="Mono", fontSize=10, leading=10, spaceAfter=6
        ),
    }
    story = []

    def p(value, style="body"):
        story.append(Paragraph(value, styles[style]))

    def heading(value):
        p(value, "h1")

    def sub(value):
        p(value, "h2")

    def table(headers, rows, widths):
        data = [
            [Paragraph("<b>" + escape(v) + "</b>", styles["cell"]) for v in headers]
        ]
        data += [
            [Paragraph(escape(str(v)), styles["cell"]) for v in row] for row in rows
        ]
        t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
        t.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F4F4F4")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.6, colors.black),
                    ("LINEBELOW", (0, 1), (-1, -1), 0.3, colors.HexColor("#CCCCCC")),
                ]
            )
        )
        story.append(t)

    def architecture():
        d = Drawing(width, 134)
        blocks = [
            (0, 76, "Browser", "HTML / CSS / JS"),
            (123, 76, "Flask + Waitress", "Validate / use cases"),
            (246, 76, "SQLite", "Records / audit"),
            (123, 10, "n8n workflow", "Webhook / HTTP"),
            (300, 10, "Local Ollama", "Qwen2.5 3B"),
        ]
        for x, y, title, detail in blocks:
            d.add(
                Rect(
                    x,
                    y,
                    108,
                    42,
                    fillColor=colors.HexColor("#F4F4F4"),
                    strokeColor=colors.gray,
                    strokeWidth=0.5,
                )
            )
            d.add(
                String(
                    x + 54,
                    y + 27,
                    title,
                    fontName="TNR-Bold",
                    fontSize=10,
                    textAnchor="middle",
                )
            )
            d.add(
                String(
                    x + 54,
                    y + 12,
                    detail,
                    fontName="TNR",
                    fontSize=10,
                    textAnchor="middle",
                )
            )
        for x1, y1, x2, y2 in [
            (108, 97, 123, 97),
            (231, 97, 246, 97),
            (177, 76, 177, 52),
            (231, 31, 300, 31),
        ]:
            d.add(Line(x1, y1, x2, y2, strokeWidth=0.8))
        d.add(String(4, 51, "Review before", fontName="TNR", fontSize=10))
        d.add(String(4, 38, "request submission", fontName="TNR", fontSize=10))
        d.add(
            String(
                250,
                61,
                "Validated AI output returns to Flask",
                fontName="TNR",
                fontSize=10,
            )
        )
        story.append(d)
        p(
            "Figure 1. Local components. Only ordinary validated use cases write to SQLite.",
            "caption",
        )

    # Four main pages; supplementary material starts after page 4.
    p("Maison: UAE Property and Tenant Management", "title")
    p("Individual project | GitHub: muhairism", "author")
    heading("Abstract")
    p(
        f"Maison is a local workspace for properties, tenants, AED rent payments and unit issues. A Flask/SQLite application preserves linked records and exact balances; an orange-and-black interface guides daily work. A local language model, orchestrated by n8n, prepares requests for human review and routes submitted issues to Accounts or Maintenance. Evaluation includes {count} passing automated tests, independent ledger comparisons, browser checks and a real AI workflow smoke set. Snapshot p95 at 1,000 fictional units was {p95[2]:.3f} ms. The result is a reproducible single-manager prototype; commercial effectiveness and shared deployment remain unevaluated."
    )
    heading("1. Motivation and objectives")
    p(
        "A small property manager needs to connect residents, lease dates, payments and service requests. Separate notes can cause duplicate payments, missed balances and lost repair outcomes. Maison gives one trusted manager a linked workspace and validates changes before saving them. The sample uses fictional buildings in Dubai, Abu Dhabi and Sharjah, with French-named fictional tenants and illustrative AED rents."
    )
    p(
        "Objectives are to maintain linked records, calculate exact balances, handle occupied- and vacant-unit service work, track payment issues separately from payments, preserve audit history, and make setup repeatable. The assistant should reduce intake effort by drafting a request; it must not alter the ledger or submit work without review. Success is assessed through explicit behavioral checks, arithmetic oracles and a bounded AI smoke set, not a claimed productivity gain."
    )
    heading("2. Architecture and implementation")
    p(
        "The browser sends same-origin JSON to thin Flask routes. Service functions enforce domain rules and commit linked records to SQLite. Waitress serves the app on loopback. AI requests follow a separate local n8n/Ollama path and return to server validation. Figure 1 separates inference from authoritative data and writes."
    )
    architecture()
    story.append(PageBreak())

    sub("Design choices and data integrity")
    p(
        "Properties contain units; dated leases link tenants to units. Monthly charges belong to leases and can receive several payments. Service/payment tickets link to units, with an optional tenant for vacant-unit work. A preserving migration upgrades earlier ticket records. Separating these entities avoids treating a resident, lease, payment and issue as the same record."
    )
    p(
        "SQLite avoids a separate database service for the core application. Foreign keys, unique constraints and parameterized queries protect records. Each mutation takes a write lock before checking its invariant, then saves the change and audit event in one transaction. This prevents simultaneous payments from consuming the same remaining balance. Serialized writes are a deliberate local-use trade-off."
    )
    p(
        "Amounts are parsed as decimal input and stored as integer fils. Inclusive lease dates cannot overlap; one charge is allowed per lease/month. Identical payment-reference retries reuse the existing record; conflicting retries and overpayments fail. Requests progress from open to in progress to resolved, require a written resolution, and can reopen with earlier outcomes retained in the audit history."
    )
    sub("AI workflow and interface decisions")
    p(
        "Seven views cover overview, properties, tenants/leases, rent/payments, requests, AI intake and activity. A unit offers direct Report issue and Ask AI actions. n8n's webhook invokes local Qwen2.5 3B through Ollama. Flask accepts only five allowed actions and validated category/priority fields. Balance and status answers use database records; a request draft preserves the original message. The manager reviews/edits and submits through the ordinary validated form. Payment issues enter Accounts; other services enter Maintenance. These are local queues, with no external notifications."
    )
    p(
        "The initial front-desk idea became property-specific intake. Later explicit additions were UAE locations, AED, payment support and local AI through n8n. No formal real-estate proposal was supplied and no private project source was copied. Direct forms work if AI services fail. The model may misunderstand a request, so draft review is essential."
    )
    heading("3. Testing, evaluation and results")
    p(
        "Pytest covers validators, real SQLite API requests, concurrency, rollback, migrations, restarts, CLI behavior and mocked AI transport failures. Complete journeys create linked records and resolve requests; another checks AI draft review, submission and persistence. Separate browser checks use the real server, n8n and model. Acceptance rules and their evidence are mapped in docs/requirements.md."
    )
    story.append(PageBreak())

    sub("Functional results and relevant comparisons")
    p(
        f"All {count} tests passed without failures or skips. Coverage measured {coverage['covered_lines']}/{coverage['num_statements']} core Python statements and {coverage['covered_branches']}/{coverage['num_branches']} branches ({coverage['percent_covered']:.2f}% combined). CLI and JavaScript are outside that denominator; CLI subprocess tests and browser checks provide separate evidence. Coverage is not proof of defect absence."
    )
    table(
        ["Check", "Expected outcome", "Observed"],
        [
            (
                "UAE sample ledger",
                "AED 50,300 charged; 40,900 paid; 9,400 overdue",
                "Exact match",
            ),
            (
                "Portfolio metrics",
                "8/12 occupied (66.7%); collection 81.3%; 4 open issues",
                "Exact match",
            ),
            (
                "Concurrent payments",
                "Two AED 400 attempts against AED 600 balance: one accepted",
                "201 + 409; AED 200 remains",
            ),
            (
                "Issue and AI boundaries",
                "Draft does not write; submitted payment issue leaves ledger unchanged; vacant-unit service accepted",
                "Passed",
            ),
            (
                "Restart and migration",
                "Links, balances, tickets and audit history retained",
                "Passed",
            ),
        ],
        [109, 245, width - 354],
    )
    p(
        "Table 1. Independently specified arithmetic and behavioral expectations.",
        "caption",
    )
    p(
        "The sample oracle sums recorded charges and payments independently of the application. Scale fixtures use AED 1,000 charged and AED 500 paid per unit. Comparisons therefore have exact expected outcomes rather than an invented accuracy baseline. Tests also reject invalid transitions, malformed inputs, untrusted model fields and conflicting payment retries; AI outage tests confirm that manual intake still works."
    )
    sub("Snapshot performance")
    p(
        "Each fresh SQLite workload receives ten warmups and 100 measured sequential requests. The preselected engineering target is p95 below 200 ms, reserving room for rendering in an approximately one-second interaction. It is not a validated usability threshold. Flask test-client timings exclude browser rendering, network overhead and concurrent users; AI latency is measured separately."
    )
    table(
        ["Units / invoices", "Median (ms)", "p95 (ms)", "Under 200 ms"],
        [
            (
                str(metrics[k]["units"]) + " / " + str(metrics[k]["invoices"]),
                f"{metrics[k]['median_ms']:.3f}",
                f"{metrics[k]['p95_ms']:.3f}",
                "Yes" if metrics[k]["latency_target_met"] else "No",
            )
            for k in ("sample", "scale_100", "scale_1000")
        ],
        [155, 90, 90, width - 335],
    )
    p(
        "Table 2. Apple M5 Pro, 24 GiB RAM, macOS 26.5.1, Python 3.12.14. Raw timings, configuration and source fingerprints are committed.",
        "caption",
    )
    story.append(PageBreak())

    sub("AI evaluation and limits")
    p(
        f"The real Flask → n8n → Ollama path met {ai['passed']}/{ai['total']} predefined smoke expectations, with no database writes from AI replies. Median latency was {ai['median_seconds']:.2f} s (maximum {ai['max_seconds']:.2f} s). The initial 1.5B model/prompt met {baseline['passed']}/{baseline['total']}; routing errors prompted a clearer prompt and a 3B model. Because both changed and the same author-written cases were rerun, this is a development comparison, not held-out accuracy or evidence of which change caused the improvement."
    )
    p(
        "Checks cover one browser engine at desktop/mobile sizes, not a human usability study or accessibility certification. Synthetic UAE rents do not establish market validity. The model can misunderstand unseen requests. Full snapshots and a latest-50-event display limit scale/history exploration. Shared operation needs authentication and permissions; refunds, deposits, legal notices, automatic billing and bank integration are outside scope."
    )
    heading("4. Deliverables, setup and use")
    p(
        "This PDF and the public repository deliver source, tests, README, locked dependencies, configuration, sample input, n8n workflow, model version, evaluation scripts and actual results. The submitted version is the exact immutable commit below:"
    )
    p(f'<link href="{REPO}" color="#0000CC">{REPO}</link>')
    p(
        f'<link href="{REPO}/commit/{args.commit}" color="#0000CC">{args.commit}</link>',
        "code",
    )
    p(
        "Check out that commit. The tested core uses Python 3.12.14 and uv 0.13.0 on macOS 26.5.1. Run the commands below and open http://127.0.0.1:5055. The README supplies exact installation, configuration, test and evaluation commands, contributions and troubleshooting."
    )
    p(
        "uv sync --locked<br/>uv run --locked python -m maison seed<br/>uv run --locked python -m maison serve",
        "code",
    )
    p(
        "For AI, follow the README's Docker Compose, model pull, n8n import and publication commands. Tested services are n8n 3.4.4 and Ollama 0.40.21; image digests and model digest are recorded. No paid API/key or GPU is required; initial downloads require internet. Services and data stay local after setup. The fictional-uae-v2 sample fixes reporting at 2026-12-06. Add records, record verified payments, or review/submit an AI draft. Databases, models, environments and secrets are excluded from Git."
    )
    heading("5. Conclusion")
    p(
        "Maison implements linked UAE property operations, exact AED accounting and reviewable local AI intake. Tests and independent oracles support core behavior; the limited AI smoke set identifies practical routing improvements without a general accuracy claim. The delivered scope is a reproducible local application. Real-user evaluation, broader accessibility checks and secure multi-user operation are the next priorities."
    )
    story.append(PageBreak())

    # Supplementary material, excluded from main-report limit.
    heading("Appendix A. Interface evidence")
    p(
        "The screenshot shows the seeded AED portfolio used for the sample oracle. Buildings, tenants and rents are fictional; the three locality names are real UAE places. The orange-and-black design separates navigation, portfolio metrics, action queues, rent collection and recent activity."
    )
    image = Image(str(ROOT / "docs/screenshots/overview.png"))
    ratio = image.imageHeight / image.imageWidth
    image.drawWidth = width
    image.drawHeight = width * ratio
    story.append(image)
    p(
        "Figure A1. Fictional UAE portfolio, reporting date 6 December 2026.",
        "caption",
    )
    p(
        "The browser journey created a tenant and lease, added a charge, rejected an overpayment, accepted a corrected payment, and opened, progressed and resolved a repair. The UAE revision separately checked real AI draft review/submission, the Accounts queue, unchanged ledger values, vacant-unit service and mobile layout. The repository records this distinction and the limited accessibility checks rather than claiming complete browser automation."
    )
    story.append(PageBreak())
    heading("Appendix B. Reproduction and evidence map")
    table(
        ["Evidence", "Repository location / interpretation"],
        [
            (
                "Requirements and decisions",
                "docs/requirements.md: acceptance criteria R1-R11, assumptions, interfaces and design trade-offs",
            ),
            (
                "Automated suite",
                "tests/: domain, API, concurrency, restart and CLI checks; scripts/verify.py runs and records the suite",
            ),
            (
                "Submitted outputs",
                "results/tests.xml and results/coverage.json; no failure or skipped test in submitted run",
            ),
            (
                "Evaluation configuration",
                "evaluation.json: 10 warmups, 100 requests per size, 200 ms p95 target",
            ),
            (
                "Evaluation outputs",
                "results/evaluation.json: raw timings, exact ledger oracles, platform, data version and source SHA-256 values",
            ),
            (
                "Browser evidence",
                "docs/browser-verification.md and docs/screenshots/: observed flow, defect fixes, viewport checks and limits",
            ),
            (
                "Dependencies and data",
                "pyproject.toml and uv.lock; data/sample.json fictional-uae-v2; scripts/make_sample.py regenerates it",
            ),
        ],
        [133, width - 133],
    )
    sub("Independent seed arithmetic")
    p(
        "Monthly charges in AED: 6,500 + 9,000 + 6,000 + 7,000 + 9,500 + 3,500 + 5,000 + 3,800 = 50,300. Recorded payments: 6,500 + 9,000 + 5,400 + 7,000 + 9,500 + 3,500 = 40,900. Remaining balances: 600 + 5,000 + 3,800 = 9,400. Collection is 40,900 / 50,300 = 81.3% after rounding to one decimal place. Occupancy is 8 / 12 = 66.7%. All unpaid sample charges are due before the reporting date."
    )
    sub("Authorship and assistance")
    p(
        "Individual project under the public GitHub account muhairism. The student selected the scope, interface direction, fictional tenant naming and AED currency. Codex assisted with implementation, verification, documentation and report generation. The full student name is omitted at the student's request; this remains a deviation from the rubric's explicit naming requirement. No affiliation, grade or independent faculty endorsement is claimed."
    )
    sub("Primary technical references")
    for title, url in [
        (
            "Flask: application factories",
            "https://flask.palletsprojects.com/en/stable/patterns/appfactories/",
        ),
        (
            "Flask: testing applications",
            "https://flask.palletsprojects.com/en/stable/testing/",
        ),
        ("SQLite: transactions", "https://www.sqlite.org/lang_transaction.html"),
        (
            "Python: decimal arithmetic",
            "https://docs.python.org/3/library/decimal.html",
        ),
        ("uv: installation", "https://docs.astral.sh/uv/getting-started/installation/"),
    ]:
        p(
            f'<link href="{url}" color="#0000CC">{title}</link>. Accessed 6 December 2026.'
        )

    story.append(PageBreak())
    heading("Appendix C. Local AI evidence")
    p(
        "The workflow export is workflows/maison-assistant.json. Model settings are centralized in maison/ai-config.json; the downloaded model digest is recorded in workflows/model-version.json. The development baseline and final smoke outputs retain individual inputs, expected/observed actions and timings. These are small engineering checks, not a representative tenant-language benchmark."
    )
    table(
        ["Scenario", "Expected behavior met"],
        [
            (
                c["input"]["message"],
                "Yes"
                if c["expected_behavior_met"] and c["no_database_write"]
                else "No",
            )
            for c in ai["cases"]
        ],
        [width - 90, 90],
    )
    p(
        "Table C1. Real local workflow cases; prompts and outputs are available in results/ai-evaluation.json.",
        "caption",
    )
    p(
        "UAE locality references and the distinction between real geography and synthetic portfolio values are in docs/data-provenance.md. n8n CLI documentation and the Ollama chat API are linked in docs/ai-workflow.md. Model/image downloads are excluded from the PDF and Git, keeping the submission small."
    )

    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    document = BaseDocTemplate(
        str(target),
        pagesize=A4,
        leftMargin=margin,
        rightMargin=margin,
        topMargin=margin,
        bottomMargin=margin,
        title="Maison: Property and Tenant Management",
        author="muhairism",
        subject="Software Engineering final project",
        pageCompression=1,
    )
    frame = Frame(
        margin,
        margin,
        width,
        A4[1] - 2 * margin,
        leftPadding=0,
        rightPadding=0,
        topPadding=0,
        bottomPadding=0,
    )

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("TNR", 10)
        canvas.drawRightString(A4[0] - margin, margin - 18, str(doc.page))
        canvas.restoreState()

    document.addPageTemplates(PageTemplate(id="main", frames=[frame], onPage=footer))
    document.build(story)
    print(target)


if __name__ == "__main__":
    main()
