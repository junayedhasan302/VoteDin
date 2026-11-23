"""
Generates the styled SDP 2 PowerPoint Presentation (docs/VoteDin_SDP2_Presentation.pptx)
using VoteDin's Midnight Election color palette.
"""
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

NAVY = RGBColor(0x07, 0x14, 0x26)
DEEP_NAVY = RGBColor(0x0B, 0x1F, 0x3A)
ROYAL = RGBColor(0x16, 0x4B, 0x9B)
ELECTRIC = RGBColor(0x3B, 0x82, 0xF6)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
MUTED = RGBColor(0x94, 0xA3, 0xB8)
SLATE_LIGHT = RGBColor(0xCB, 0xD5, 0xE1)

SLIDES_DATA = [
    (
        'Problem Statement & Motivation',
        'Why Academic Institutions Need Custom Digital Elections',
        [
            'Manual paper elections are slow, error-prone, and difficult to audit across departments and batches.',
            'Every election requires distinct rules (University-wide, Department-only, Intake/Batch CR, or Delegate lists).',
            'Verifying voter identity while preventing double voting and keeping ballots secret is hard without structured software.',
            'Existing web tools often lack offline LAN readiness, role separation, or transparent ranked-choice tallying.',
        ],
    ),
    (
        'Project Identity & Objectives',
        'VoteDin — Online Custom Voting System (SDP 2)',
        [
            'Native Windows Desktop Application (PyWebView) + Central LAN Server (Django 6.1 + Waitress WSGI).',
            'Five distinct server-enforced roles: Super Admin, Admin, Manager, Judge/Observer, and Voter.',
            'Backend Dynamic Eligibility Engine with configurable AND/OR rules and manual voter whitelists.',
            'Secret ballot separation, Single / Multiple / Ranked Choice (IRV) voting, Chart.js analytics, CSV/PDF reports.',
            'Bilingual English & Bangla UI, persistent Light & Dark themes, audit logs, and validated online backups.',
        ],
    ),
    (
        'Desktop & LAN Network Architecture',
        'Central Server Hosting with Zero Direct Client DB Access',
        [
            'Central Server PC runs Django under multi-threaded Waitress WSGI (0.0.0.0:8000) with local SQLite.',
            'LAN Client PCs connect over HTTP via PyWebView Desktop Client (start_client.bat) or browser.',
            'Client computers never access or lock db.sqlite3 directly; all writes pass through transactional APIs.',
            'All frontend libraries (Bootstrap 5, Icons, Chart.js) are bundled locally for 100% offline LAN operation.',
            'Environment-driven PostgreSQL support (DB_ENGINE=postgresql) ensures straightforward production migration.',
        ],
    ),
    (
        'Five-Role Governance & Access Control',
        'Strict Server-Side Authorization on Every Protected Endpoint',
        [
            'Super Admin: Full governance, manages Admins/users/roles, Audit Logs, System Settings, and Backups.',
            'Admin: Election & Candidate CRUD, Voter registration & identity verification, Eligibility, Manager/Judge assignment.',
            'Manager: Scoped strictly to assigned elections and their candidates/eligibility; blocked from unrelated polls.',
            'Judge / Observer: Read-only monitoring of assigned elections and official reports; cannot vote or edit records.',
            'Voter: Self-registration, profile & ID submission, eligible election discovery, final ballot casting, receipts.',
        ],
    ),
    (
        'Database Architecture & Secret Ballot Design',
        'Structural Separation Between Identity and Candidate Selection',
        [
            'Normalized 10-app Django ORM schema with composite indexes and database-level UniqueConstraints.',
            'BallotParticipation stores (election, voter, voted_at, receipt_code) with UniqueConstraint(election, voter).',
            'AnonymousVote & AnonymousVoteSelection store UUID ballots and candidate ranks with ZERO voter foreign key.',
            'Coarsened 5-minute cast_bucket timestamps reduce timing correlation; Audit Logs never record ballot choices.',
            'Documented honestly: academic secret-ballot architecture (not claiming cryptographic E2E-V against root server compromise).',
        ],
    ),
    (
        'Dynamic Eligibility Engine',
        'Backend-Evaluated AND/OR Rules with Clear Explanations',
        [
            'Mandatory security gates: Voter role, Active account, Identity Verified, optional Email Verified.',
            'Configurable criteria: Institution, Department, Intake/Batch, Student ID/prefixes, Membership Status, Email Domain.',
            'Supports AND (match all) or OR (match any), Manual Voter Whitelists, and Custom Condition Clauses.',
            'Live Eligibility Preview in the Admin portal lets administrators inspect matched voters before publishing.',
            'Re-evaluated server-side immediately before accepting every ballot — frontend claims are never trusted.',
        ],
    ),
    (
        'Voting Engine & Instant-Runoff Counting (IRV)',
        'Three Voting Methods with Atomic Concurrency Safety',
        [
            'Single Choice: Exact single candidate selection with plurality tallying.',
            'Multiple Choice: Configurable max_choices validation enforced server-side and client-side.',
            'Ranked Choice (IRV): Unique consecutive preference ranking with full round-by-round elimination & redistribution.',
            'Transactional submission inside transaction.atomic(): duplicate and concurrent double-votes rejected by DB constraint.',
            'Review & Confirmation modal before final submission + opaque confirmation receipt code (VD-...).',
        ],
    ),
    (
        'UI/UX — Midnight Election Design System',
        'Minimalist, Desktop-Grade Academic Interface',
        [
            'Curated palette: Midnight Navy (#071426), Deep Navy (#0B1F3A), Royal Blue (#164B9B), Electric Blue (#3B82F6).',
            'Persistent Dark and Light themes stored per session and authenticated User profile.',
            'Instant English / Bangla (বাংলা) language switching with clean Bengali font fallbacks.',
            'Separate focused workspaces: Sidebar desktop console for Staff; streamlined Voter Portal for voters.',
            'Interactive Chart.js analytics, search, filtering, pagination, in-app notifications, and printable reports.',
        ],
    ),
    (
        'Security, Audit Logging & Automated Backups',
        'Defense-in-Depth for Academic LAN Deployment',
        [
            'Django CSRF protection, PBKDF2 password hashing, HTTP-only sessions, and 429 login brute-force rate limiting.',
            'Strict file upload validation (extension allowlist, 5 MB cap, Pillow image verification) and DEBUG=False in LAN mode.',
            'AuditLog captures logins, verifications, election lifecycle changes, result publication, and backups.',
            'Online SQLite backups via sqlite3.Connection.backup() stored in backups/ outside public static/media.',
            'Every backup is verified with PRAGMA integrity_check and fingerprinted with a SHA-256 checksum.',
        ],
    ),
    (
        'Automated Testing & Verification Results',
        'Verified End-to-End Against Real Execution',
        [
            '14 / 14 automated Django tests PASSED (0 failures, 0 errors) in 24.15 seconds.',
            'Verified 4-thread concurrent ballot submission: exactly 1 accepted, 3 duplicates atomically rejected.',
            'Verified multi-round IRV elimination & redistribution, CSV export, and ReportLab PDF generation.',
            '39 / 39 application endpoints verified returning HTTP 200 against seeded academic demo data.',
            'Waitress WSGI server, WhiteNoise offline static serving, and live SQLite backup verified cleanly.',
        ],
    ),
    (
        'Live Demonstration & Future Roadmap',
        'Demo Scenarios & Path to Production Governance',
        [
            'Scenario A: University-wide Student Council Election (Single Choice, Live Aggregated Results).',
            'Scenario B: CSE Department Committee Election (Multiple Choice max 2, Dept-restricted).',
            'Scenario C: CSE Intake 52 Class Representative Election (Ranked Choice IRV, Dept + Intake AND rule).',
            'Live demonstration of ineligible rejection, voter verification approval, single vote, duplicate block, and PDF export.',
            'Future Production Roadmap: HTTPS/TLS reverse proxy, PostgreSQL cluster, independent audit, and E2E-V cryptography.',
        ],
    ),
]


def add_background(slide, color=NAVY):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def build_deck(output_path: Path):
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    # Slide 1: Cover Slide
    s0 = prs.slides.add_slide(blank_layout)
    add_background(s0, NAVY)

    accent_bar = s0.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.28), Inches(7.5))
    accent_bar.fill.solid()
    accent_bar.fill.fore_color.rgb = ELECTRIC
    accent_bar.line.fill.background()

    badge = s0.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.1), Inches(1.65), Inches(3.2), Inches(0.48))
    badge.fill.solid()
    badge.fill.fore_color.rgb = ROYAL
    badge.line.fill.background()
    tf = badge.text_frame
    tf.text = 'SDP 2 ACADEMIC PROJECT'
    tf.paragraphs[0].font.size = Pt(13)
    tf.paragraphs[0].font.bold = True
    tf.paragraphs[0].font.color.rgb = WHITE
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER

    title_box = s0.shapes.add_textbox(Inches(1.1), Inches(2.35), Inches(11.0), Inches(1.5))
    tf = title_box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = 'VoteDin'
    p.font.size = Pt(58)
    p.font.bold = True
    p.font.color.rgb = WHITE

    sub_box = s0.shapes.add_textbox(Inches(1.1), Inches(3.75), Inches(10.5), Inches(1.1))
    tf = sub_box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = 'Online Custom Voting System — Windows Desktop & LAN Election Platform'
    p.font.size = Pt(24)
    p.font.color.rgb = ELECTRIC

    meta_box = s0.shapes.add_textbox(Inches(1.1), Inches(5.4), Inches(10.5), Inches(1.0))
    tf = meta_box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = 'Python 3.14  •  Django 6.1  •  Waitress WSGI  •  PyWebView  •  SQLite  •  Bootstrap 5  •  EN / বাংলা'
    p.font.size = Pt(15)
    p.font.color.rgb = MUTED

    # Content Slides
    for idx, (heading, subtitle, bullets) in enumerate(SLIDES_DATA, start=2):
        slide = prs.slides.add_slide(blank_layout)
        add_background(slide, NAVY)

        # Top header bar
        top = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(1.45))
        top.fill.solid()
        top.fill.fore_color.rgb = DEEP_NAVY
        top.line.fill.background()

        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(1.45), Inches(13.333), Inches(0.04))
        line.fill.solid()
        line.fill.fore_color.rgb = ROYAL
        line.line.fill.background()

        h_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.28), Inches(11.2), Inches(0.6))
        tf = h_box.text_frame
        p = tf.paragraphs[0]
        p.text = heading
        p.font.size = Pt(28)
        p.font.bold = True
        p.font.color.rgb = WHITE

        s_box = slide.shapes.add_textbox(Inches(0.8), Inches(0.9), Inches(11.2), Inches(0.4))
        tf = s_box.text_frame
        p = tf.paragraphs[0]
        p.text = subtitle
        p.font.size = Pt(15)
        p.font.color.rgb = ELECTRIC

        # Content surface panel
        panel = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8), Inches(1.9), Inches(11.73), Inches(4.85))
        panel.fill.solid()
        panel.fill.fore_color.rgb = DEEP_NAVY
        panel.line.color.rgb = ROYAL
        panel.line.width = Pt(1)

        b_box = slide.shapes.add_textbox(Inches(1.15), Inches(2.2), Inches(11.0), Inches(4.3))
        tf = b_box.text_frame
        tf.word_wrap = True
        for i, item in enumerate(bullets):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = f'▸  {item}'
            p.font.size = Pt(18)
            p.font.color.rgb = SLATE_LIGHT
            p.space_after = Pt(16)

        # Footer
        f_box = slide.shapes.add_textbox(Inches(0.8), Inches(6.95), Inches(11.73), Inches(0.35))
        tf = f_box.text_frame
        p = tf.paragraphs[0]
        p.text = f'VoteDin — Online Custom Voting System (SDP 2)                                                                                    Slide {idx} / {len(SLIDES_DATA) + 1}'
        p.font.size = Pt(11)
        p.font.color.rgb = MUTED

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    print(f'Presentation generated: {output_path}')


if __name__ == '__main__':
    out = Path(__file__).resolve().parent.parent / 'docs' / 'VoteDin_SDP2_Presentation.pptx'
    build_deck(out)
