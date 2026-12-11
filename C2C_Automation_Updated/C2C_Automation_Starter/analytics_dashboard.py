
import csv
import html
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"

RECRUITERS_FILE = OUTPUT_DIR / "recruiters.csv"
HISTORY_FILE = OUTPUT_DIR / "email_sent_history.csv"
DASHBOARD_FILE = OUTPUT_DIR / "analytics_dashboard.html"


def read_csv(path):
    if not path.exists():
        return []

    with open(path, "r", newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def clean(value):
    return html.escape(str(value or "").strip())


def is_true(value):
    return str(value).strip().lower() in ("1", "true", "yes")


def get_value(row, *names):
    normalized = {
        str(key).strip().lower().replace(" ", "_"): value
        for key, value in row.items()
    }

    for name in names:
        value = normalized.get(name.lower().replace(" ", "_"))
        if value is not None and str(value).strip():
            return str(value).strip()

    return ""


def get_number(value):
    try:
        return int(float(value or 0))
    except (ValueError, TypeError):
        return 0


def make_bar(label, value, total):
    percentage = (value / total * 100) if total else 0

    return f"""
    <div class="bar-item">
        <div class="bar-heading">
            <span>{clean(label)}</span>
            <strong>{value}</strong>
        </div>
        <div class="bar-track">
            <div class="bar-fill" style="width:{percentage:.2f}%"></div>
        </div>
    </div>
    """


def generate_dashboard():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    recruiters = read_csv(RECRUITERS_FILE)
    history = read_csv(HISTORY_FILE)

    total_posts = len(recruiters)

    relevant = sum(
        1 for row in recruiters
        if is_true(get_value(row, "is_relevant"))
    )

    other_posts = total_posts - relevant

    statuses = [
        get_value(row, "email_sent_status").lower()
        for row in history
    ]

    emails_sent = statuses.count("sent")
    emails_failed = statuses.count("failed")
    emails_pending = statuses.count("pending")

    emails_preview = sum(
        1 for status in statuses
        if status in ("preview", "preview_only", "draft")
    )

    followups_completed = sum(
        get_number(get_value(row, "followup_count"))
        for row in history
    )

    replies_received = sum(
        1 for row in history
        if is_true(get_value(row, "replied"))
    )

    reply_rate = (
        replies_received / emails_sent * 100
        if emails_sent else 0
    )

    generated_at = datetime.now().strftime(
        "%d %b %Y, %I:%M %p"
    )

    # Match outreach history with recruiter email addresses.
    history_by_email = {}

    for row in history:
        email = get_value(
            row, "email", "recruiter_email", "to"
        ).lower()

        if email:
            history_by_email[email] = row

    # Summary cards.
    stats = [
        ("Posts Collected", total_posts, "blue"),
        ("Relevant Recruiters", relevant, "green"),
        ("Emails Sent", emails_sent, "blue"),
        ("Email Previews", emails_preview, "purple"),
        ("Pending Emails", emails_pending, "orange"),
        ("Failed Emails", emails_failed, "red"),
        ("Follow-ups Completed", followups_completed, "purple"),
        ("Replies Received", replies_received, "green"),
    ]

    cards = ""

    for label, value, color in stats:
        cards += f"""
        <div class="stat-card">
            <div class="stat-label">{clean(label)}</div>
            <div class="stat-value {color}">{value}</div>
        </div>
        """

    # Recruiter table.
    table_rows = ""

    for row in recruiters:
        name = get_value(
            row, "author", "recruiter_name", "name"
        ) or "Unknown"

        email = get_value(
            row, "email", "recruiter_email", "email_id"
        )

        role = get_value(
            row, "role", "job_title", "position"
        ) or "Not specified"

        location = get_value(
            row, "location", "job_location"
        ) or "Not specified"

        posted = get_value(
            row, "posted_at", "post_date", "date"
        ) or "Not specified"

        is_relevant = is_true(
            get_value(row, "is_relevant")
        )

        history_row = history_by_email.get(email.lower(), {})

        outreach_status = get_value(
            history_row, "email_sent_status"
        ) or "Not contacted"

        replied = is_true(
            get_value(history_row, "replied")
        )

        if replied:
            outreach_status = "Replied"

        relevance_label = (
            '<span class="pill green-pill">Relevant</span>'
            if is_relevant else
            '<span class="pill gray-pill">Not relevant</span>'
        )

        table_rows += f"""
        <tr>
            <td>{clean(name)}</td>
            <td>{clean(email) or "—"}</td>
            <td>{clean(role)}</td>
            <td>{clean(location)}</td>
            <td>{clean(posted)}</td>
            <td>{relevance_label}</td>
            <td>{clean(outreach_status)}</td>
        </tr>
        """

    if not table_rows:
        table_rows = """
        <tr>
            <td colspan="7" class="empty">
                No recruiter records available yet.
            </td>
        </tr>
        """

    # Charts.
    recruiter_chart = (
        make_bar("Relevant", relevant, total_posts)
        + make_bar("Other posts", other_posts, total_posts)
    )

    outreach_total = (
        emails_sent + emails_pending
        + emails_failed + emails_preview
    )

    outreach_chart = (
        make_bar("Sent", emails_sent, outreach_total)
        + make_bar("Pending", emails_pending, outreach_total)
        + make_bar("Failed", emails_failed, outreach_total)
        + make_bar("Preview only", emails_preview, outreach_total)
    )

    missing_files = []

    if not RECRUITERS_FILE.exists():
        missing_files.append("recruiters.csv")

    if not HISTORY_FILE.exists():
        missing_files.append("email_sent_history.csv")

    file_status = (
        "Missing: " + ", ".join(missing_files)
        if missing_files else "All CSV source files found"
    )

    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">

<title>C2C Recruitment Analytics</title>

<style>
* {{
    box-sizing: border-box;
}}

body {{
    margin: 0;
    padding: 30px;
    background: #0b1020;
    color: #e5e7eb;
    font-family: Arial, sans-serif;
}}

.container {{
    max-width: 1400px;
    margin: auto;
}}

.header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 15px;
    margin-bottom: 30px;
}}

.header h1 {{
    margin: 0 0 8px;
    font-size: 30px;
}}

.subtitle, .muted {{
    color: #9ca3af;
}}

.header button {{
    padding: 11px 18px;
    background: #2563eb;
    color: white;
    border: none;
    border-radius: 8px;
    cursor: pointer;
    font-weight: bold;
}}

.grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
    gap: 16px;
}}

.stat-card, .panel {{
    background: #151d31;
    border: 1px solid #26334d;
    border-radius: 13px;
    padding: 22px;
}}

.stat-label {{
    color: #9ca3af;
    font-size: 14px;
}}

.stat-value {{
    font-size: 34px;
    font-weight: bold;
    margin-top: 13px;
}}

.blue {{ color: #60a5fa; }}
.green {{ color: #34d399; }}
.purple {{ color: #c084fc; }}
.orange {{ color: #fbbf24; }}
.red {{ color: #f87171; }}

.panel {{
    margin-top: 23px;
}}

.panel h2 {{
    font-size: 19px;
    margin: 0 0 20px;
}}

.chart-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 20px;
}}

.bar-item {{
    margin-bottom: 20px;
}}

.bar-heading {{
    display: flex;
    justify-content: space-between;
    margin-bottom: 8px;
    font-size: 14px;
}}

.bar-track {{
    height: 10px;
    background: #273449;
    border-radius: 20px;
    overflow: hidden;
}}

.bar-fill {{
    height: 100%;
    background: #60a5fa;
    border-radius: 20px;
}}

.rate {{
    font-size: 40px;
    font-weight: bold;
    color: #34d399;
}}

.search {{
    width: 100%;
    max-width: 400px;
    padding: 12px;
    background: #0b1020;
    color: white;
    border: 1px solid #35445f;
    border-radius: 8px;
    margin-bottom: 17px;
}}

.table-wrap {{
    overflow-x: auto;
}}

table {{
    width: 100%;
    border-collapse: collapse;
    min-width: 900px;
}}

th, td {{
    padding: 13px;
    text-align: left;
    border-bottom: 1px solid #26334d;
    font-size: 13px;
}}

th {{
    color: #93c5fd;
    background: #10182a;
}}

tr:hover {{
    background: #1b2942;
}}

.pill {{
    padding: 5px 9px;
    border-radius: 20px;
    font-size: 11px;
    white-space: nowrap;
}}

.green-pill {{
    background: #064e3b;
    color: #6ee7b7;
}}

.gray-pill {{
    background: #374151;
    color: #d1d5db;
}}

.empty {{
    text-align: center;
    color: #9ca3af;
    padding: 30px;
}}

.footer {{
    margin-top: 30px;
    color: #6b7280;
    font-size: 12px;
    line-height: 1.8;
}}

@media(max-width: 600px) {{
    body {{ padding: 16px; }}
    .header h1 {{ font-size: 23px; }}
}}
</style>
</head>

<body>
<div class="container">

    <div class="header">
        <div>
            <h1>C2C Recruitment Analytics</h1>
            <div class="subtitle">
                Recruitment, recruiter qualification and outreach overview
            </div>
        </div>

        <button onclick="window.location.reload()">
            Refresh Page
        </button>
    </div>

    <div class="grid">
        {cards}
    </div>

    <div class="chart-grid">
        <div class="panel">
            <h2>Recruiter Qualification</h2>
            {recruiter_chart}
        </div>

        <div class="panel">
            <h2>Outreach Status</h2>
            {outreach_chart}
        </div>
    </div>

    <div class="panel">
        <h2>Outreach Reply Rate</h2>
        <div class="rate">{reply_rate:.2f}%</div>
        <p class="muted">
            Replies received divided by successfully sent emails.
            Preview-only emails are excluded.
        </p>
    </div>

    <div class="panel">
        <h2>Recruiter Records</h2>

        <input
            type="text"
            class="search"
            id="searchInput"
            placeholder="Search name, email, role or location..."
            onkeyup="filterTable()"
        >

        <div class="table-wrap">
            <table id="recruiterTable">
                <thead>
                    <tr>
                        <th>Recruiter</th>
                        <th>Email</th>
                        <th>Role</th>
                        <th>Location</th>
                        <th>Post Date</th>
                        <th>Qualification</th>
                        <th>Outreach Status</th>
                    </tr>
                </thead>

                <tbody>
                    {table_rows}
                </tbody>
            </table>
        </div>
    </div>

    <div class="panel">
        <h2>System Information</h2>
        <p>Recruiter CSV records: {len(recruiters)}</p>
        <p>Email history records: {len(history)}</p>
        <p>Source files: {clean(file_status)}</p>
        <p class="muted">
            To update the dashboard with new CSV data, run
            <strong>python analytics_dashboard.py</strong> again.
        </p>
    </div>

    <div class="footer">
        Generated on {clean(generated_at)}<br>
        C2C Recruitment Automation System
    </div>

</div>

<script>
function filterTable() {{
    const input = document.getElementById("searchInput");
    const filter = input.value.toLowerCase();
    const rows = document.querySelectorAll(
        "#recruiterTable tbody tr"
    );

    rows.forEach(row => {{
        const text = row.innerText.toLowerCase();
        row.style.display = text.includes(filter) ? "" : "none";
    }});
}}
</script>

</body>
</html>
"""

    DASHBOARD_FILE.write_text(html_content, encoding="utf-8")

    print("C2C Analytics Dashboard")
    print("-----------------------")
    print(f"Recruiter posts: {total_posts}")
    print(f"Relevant recruiters: {relevant}")
    print(f"Emails sent: {emails_sent}")
    print(f"Email previews: {emails_preview}")
    print(f"Pending emails: {emails_pending}")
    print(f"Failed emails: {emails_failed}")
    print(f"Follow-ups completed: {followups_completed}")
    print(f"Replies received: {replies_received}")
    print(f"Reply rate: {reply_rate:.2f}%")
    print()
    print(f"Dashboard created: {DASHBOARD_FILE}")


if __name__ == "__main__":
    generate_dashboard()
