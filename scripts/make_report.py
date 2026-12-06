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
        d = Drawing(width, 105)
        blocks = [
            (0, 83, "Browser", "HTML, CSS, JS"),
            (123, 83, "HTTP interface", "Flask + Waitress"),
            (246, 83, "Use cases", "Services + domain rules"),
            (369, 83, "Persistence", "SQLite + audit events"),
        ]
        bw = 84
        for x, y, title, detail in blocks:
            d.add(
                Rect(
                    x,
                    36,
                    bw,
                    52,
                    fillColor=colors.HexColor("#F7F7F7"),
                    strokeColor=colors.HexColor("#777777"),
                    strokeWidth=0.5,
                )
            )
            d.add(
                String(
                    x + bw / 2,
                    68,
                    title,
                    fontName="TNR-Bold",
                    fontSize=10,
                    textAnchor="middle",
                )
            )
            words = detail.split(" / ") if " / " in detail else detail.split(" + ")
            for i, word in enumerate(words):
                d.add(
                    String(
                        x + bw / 2,
                        54 - i * 10,
                        word,
                        fontName="TNR",
                        fontSize=10,
                        textAnchor="middle",
                    )
                )
        for start, end in [(84, 123), (207, 246), (330, 369)]:
            d.add(Line(start + 3, 62, end - 5, 62, strokeWidth=0.8))
            d.add(
                Polygon(
                    [end - 5, 62, end - 11, 65, end - 11, 59], fillColor=colors.black
                )
            )
        d.add(
            String(
                width / 2,
                15,
                "JSON / CSV responses return to the same-origin browser; data stays on this computer.",
                fontName="TNR",
                fontSize=10,
                textAnchor="middle",
            )
        )
        story.append(d)
        p(
            "Figure 1. Implemented component responsibilities and request flow.",
            "caption",
        )

    # Main report, page 1.
    p("Maison: Property and Tenant Management", "title")
    p("Individual project | GitHub: muhairism", "author")
    heading("Abstract")
    p(
        f"Maison is a local workspace for managing properties, tenants, rent and maintenance. It combines an orange-and-black browser interface with Python, Flask and SQLite. The system prevents overlapping leases and overpayments, accepts partial payments, and records maintenance progress with an audit history. All amounts use AED and exact integer fils. Evaluation includes {count} passing automated tests, an application-restart journey, browser checks and deterministic ledger comparisons. At 1,000 fictional units, the measured snapshot p95 was {p95[2]:.3f} ms through the local test client. The result is a reproducible single-manager application; shared deployment and real-user effectiveness remain unevaluated."
    )
    heading("1. Motivation and objectives")
    p(
        "A small property manager needs to connect residents, lease dates, payments and repair requests without losing the relationship between them. Separate notes and spreadsheets make it easy to enter a payment twice, overlook a remaining balance or lose the reason a repair was marked complete. Maison provides one operational view and validates these changes before saving them."
    )
    p(
        "The intended user is one trusted manager using a local computer. Objectives are to maintain linked records, calculate exact rent balances, guide maintenance from intake to resolution, preserve changes after restarting, and make installation and evaluation repeatable. Success requires exact agreement with ledger oracles, rejection of invalid state changes and a complete saved workflow. A local response-time budget is evaluated separately; no measured productivity improvement is claimed."
    )
    heading("2. Architecture and implementation")
    p(
        "The browser submits same-origin JSON requests to thin Flask routes. Service functions coordinate the use cases, domain functions validate values and transitions, and SQLite stores linked records. Waitress serves the application on loopback. Figure 1 shows this boundary: the server, rather than the browser, enforces correctness."
    )
    architecture()
    story.append(PageBreak())

    # Main report, page 2.
    sub("Design choices and data integrity")
    p(
        "The application factory supports independent configurations and temporary test databases. Properties contain units; tenants and units are joined by dated leases. Each lease can have monthly charges, and each charge can have several payments. A maintenance request links a resident and unit. This separation avoids treating a tenant profile, lease, payment and repair as the same record."
    )
    p(
        "SQLite removes the need to install a separate database server. Foreign keys, unique constraints and parameterized queries protect the relational data. Every mutation starts a write transaction before checking its invariant, then saves both the change and its audit event. This prevents two simultaneous payments from both consuming the same remaining balance. The trade-off is serialized writes, appropriate to the local scope rather than proof of multi-user scalability."
    )
    p(
        "Money is parsed as decimal input and stored as integer fils, so a 0.01 AED difference is checked exactly. Lease dates are inclusive; a new lease may start the following day. One charge is allowed per lease and month. Identical payment-reference retries reuse the existing record; a different payload with that reference is rejected. Maintenance follows open, in progress and resolved states, requires a resolution, and can be reopened while retaining the previous outcome in the audit log."
    )
    sub("Interface and changes from the initial idea")
    p(
        "The six views cover overview, properties, tenants and leases, rent and payments, maintenance, and activity. Search, filters, labeled forms, error messages and responsive tables support the main workflow. The earlier front-desk idea became linked property-maintenance intake rather than an AI classifier. No formal real-estate proposal was supplied; the implemented scope follows the user brief. AED replaced the initial euro display at the user's request. No prior private project code was copied."
    )
    heading("3. Testing, evaluation and results")
    p(
        "Requirements and acceptance criteria are recorded in docs/requirements.md before the benchmark results. Pytest exercises pure validators, real SQLite-backed API requests, concurrent writes, rollback, persistence and CLI behavior. A complete API journey creates a tenant, lease, charge, payment and repair, resolves the repair, then starts another application instance on the same database and compares the saved state. Browser checks additionally exercised intake, search, validation feedback, payment and resolution screens."
    )
    story.append(PageBreak())

    # Main report, page 3.
    sub("Functional results and relevant comparisons")
    p(
        f"All {count} automated tests passed with no failures or skips. Coverage measured {coverage['covered_lines']}/{coverage['num_statements']} core Python statements and {coverage['covered_branches']}/{coverage['num_branches']} branches ({coverage['percent_covered']:.2f}% combined). The denominator excludes the CLI entry point and JavaScript; CLI subprocess tests and the recorded browser checks provide separate evidence. Coverage describes exercised paths, not proof that all defects are absent."
    )
    table(
        ["Check", "Expected outcome", "Observed"],
        [
            (
                "Seed ledger, 12 units",
                "AED 9,480 charged; 6,530 paid; 2,950 overdue",
                "Exact match",
            ),
            (
                "Derived portfolio metrics",
                "8/12 occupied (66.7%); collection 68.9%; 3 open requests",
                "Exact match",
            ),
            (
                "Concurrent payment conflict",
                "Two AED 400 attempts against AED 600 balance: only one accepted",
                "201 and 409; AED 200 remains",
            ),
            (
                "Invalid or repeated operations",
                "Overpayment, overlap and invalid transitions rejected; identical payment retry stored once",
                "Passed",
            ),
            (
                "Complete workflow and restart",
                "Saved links, balances and resolution survive new application instance",
                "Passed",
            ),
        ],
        [109, 245, width - 354],
    )
    p(
        "Table 1. Comparisons use independently specified expected behavior and arithmetic.",
        "caption",
    )
    p(
        "The sample totals were checked against an independent arithmetic oracle, not another application function. Scale fixtures use AED 1,000 charged and AED 500 paid per unit, making aggregate expectations explicit. An incorrect expected sample total was discovered and corrected during development. A malformed status-type failure and a hidden-dialog-button display defect were also fixed and rechecked."
    )
    sub("Performance method and limits")
    p(
        "Each workload uses a fresh SQLite file, ten warmup requests and 100 measured sequential snapshot requests. The engineering criterion is p95 below 200 ms, reserving room for rendering in an approximately one-second interaction. This budget was selected before the benchmark; it is not a validated usability threshold. Measurements use Flask's test client and exclude network latency, browser rendering and concurrent users."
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
        "Table 2. One local run on Apple M5 Pro, 24 GiB RAM, macOS 26.5.1, Python 3.12.14. Raw timings and source fingerprints are committed.",
        "caption",
    )
    story.append(PageBreak())

    # Main report, page 4.
    sub("Evaluation boundaries")
    p(
        "The browser check covered one engine at desktop and 390-pixel mobile width; the inspected mobile page had no document-level horizontal overflow. It is not a screen-reader certification or human usability study. Synthetic data do not establish commercial effectiveness, legal compliance or real rental-market behavior. The full-snapshot API and latest-50-event display limit scaling and historical exploration. Shared deployment needs authentication, permissions, backup operations and additional load/security testing. Refunds, deposits, prorating and automatic billing are outside this version."
    )
    heading("4. Deliverables, setup and use")
    p(
        "The deliverable is this PDF with appendices and the public repository below. The repository contains source code, tests, the README, locked dependencies, configuration examples, fictional input, evaluation configuration/scripts and measured results. It excludes virtual environments, caches, local databases and credentials. The exact submitted version is the immutable commit shown here:"
    )
    p(f'<link href="{REPO}" color="#0000CC">{REPO}</link>')
    p(
        f'<link href="{REPO}/commit/{args.commit}" color="#0000CC">{args.commit}</link>',
        "code",
    )
    p(
        "Clone the repository and check out that commit. The tested setup uses Python 3.12.14 and uv 0.13.0 on macOS 26.5.1. From the repository directory, run the three commands below, then open http://127.0.0.1:5055. The README supplies exact installation, configuration, troubleshooting, testing and evaluation commands, the hardware context and contribution disclosure."
    )
    p(
        "uv sync --locked<br/>uv run --locked python -m maison seed<br/>uv run --locked python -m maison serve",
        "code",
    )
    p(
        "The first run loads fictional-v1 sample data. The default reporting date, 2026-12-06, keeps occupancy and overdue results reproducible; it can be changed in a local configuration copy. Add a tenant and lease, create a rent charge, record a payment with a unique reference, and move a maintenance request through its statuses. The database persists across restarts. No GPU, paid API, external model or external dataset is required. Internet access is needed only for initial downloads; this version has no authentication and is restricted to local use."
    )
    heading("5. Conclusion")
    p(
        "Maison delivers a working, bounded property-management workflow with exact AED balances, guarded lease and payment operations, and traceable maintenance resolution. Automated behavioral checks, restart verification and independent ledger comparisons support the core correctness claims; the measured local API timings met the declared budget at all three tested sizes. The main contribution is a maintainable, reproducible implementation of these requirements. Future work should prioritize real-user evaluation, broader accessibility checks, paginated history and secure multi-user operation before adding further features."
    )
    story.append(PageBreak())

    # Supplementary material, excluded from main-report limit.
    heading("Appendix A. Interface evidence")
    p(
        "The screenshot shows the seeded AED portfolio used for the sample oracle. All tenants, addresses and values are fictional. The orange-and-black design separates navigation, portfolio metrics, action queues, rent collection and recent activity."
    )
    image = Image(str(ROOT / "docs/screenshots/overview.png"))
    ratio = image.imageHeight / image.imageWidth
    image.drawWidth = width
    image.drawHeight = width * ratio
    story.append(image)
    p(
        "Figure A1. Maison overview with the reporting date fixed at 6 December 2026.",
        "caption",
    )
    p(
        "The browser journey created a tenant and lease, added a charge, rejected an overpayment, accepted a corrected payment, and opened, progressed and resolved a repair. Following the AED refactor, the automated suite and currency displays were rechecked. The repository records this distinction and the limited accessibility checks rather than claiming complete browser automation."
    )
    story.append(PageBreak())
    heading("Appendix B. Reproduction and evidence map")
    table(
        ["Evidence", "Repository location / interpretation"],
        [
            (
                "Requirements and decisions",
                "docs/requirements.md: acceptance criteria R1-R9, assumptions, interfaces and design trade-offs",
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
                "pyproject.toml and uv.lock; data/sample.json fictional-v1; scripts/make_sample.py regenerates it",
            ),
        ],
        [133, width - 133],
    )
    sub("Independent seed arithmetic")
    p(
        "Monthly charges in AED: 1,250 + 1,450 + 1,100 + 980 + 1,200 + 1,150 + 1,300 + 1,050 = 9,480. Recorded payments: 1,250 + 1,450 + 500 + 980 + 1,200 + 1,150 = 6,530. Remaining balances: 600 + 1,300 + 1,050 = 2,950. Collection is 6,530 / 9,480 = 68.9% after rounding to one decimal place. Occupancy is 8 / 12 = 66.7%. All unpaid sample charges are due before the reporting date."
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
