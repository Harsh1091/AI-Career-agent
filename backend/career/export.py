"""Excel/CSV export (sections 19, 20). PostgreSQL/Mongo is the source of truth;
Excel is a generated report. Generation is triggered on demand."""
import io
import csv

EXPORT_COLUMNS = [
    ("id", "Application ID"),
    ("applied_at", "Date Applied"),
    ("company", "Company"),
    ("title", "Job Title"),
    ("platform", "Platform"),
    ("job_url", "Job URL"),
    ("location", "Location"),
    ("match_score", "Match Score"),
    ("matched_skills", "Skills Matched"),
    ("missing_skills", "Skills Missing"),
    ("resume_used", "Resume Used"),
    ("cover_letter_used", "Cover Letter Used"),
    ("status", "Application Status"),
    ("submission_status", "Submission Status"),
    ("updated_at", "Last Updated"),
    ("notes", "Notes"),
]


def _row(app: dict) -> list:
    out = []
    for key, _ in EXPORT_COLUMNS:
        v = app.get(key, "")
        if isinstance(v, list):
            v = ", ".join(str(x) for x in v)
        if v is None:
            v = ""
        out.append(v)
    return out


def to_xlsx(apps: list[dict]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment

    wb = Workbook()
    ws = wb.active
    ws.title = "Applications"
    headers = [label for _, label in EXPORT_COLUMNS]
    ws.append(headers)
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="left", vertical="center")
    for app in apps:
        ws.append(_row(app))
    widths = [22, 22, 16, 26, 12, 34, 20, 12, 30, 30, 14, 16, 18, 16, 22, 30]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = w
    ws.freeze_panes = "A2"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def to_csv(apps: list[dict]) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([label for _, label in EXPORT_COLUMNS])
    for app in apps:
        writer.writerow(_row(app))
    return buf.getvalue().encode("utf-8")
