import csv
import io

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

COLUMNS = ["lead_id", "company_name", "industry", "city", "state", "country", "company_website", "domain", "source_name", "source_url",
           "discovered_at", "last_checked_at", "record_status", "public_business_email", "email_verification_status", "public_business_phone",
           "whatsapp_number", "contact_page_url", "contact_verification_status", "website_title", "meta_description", "pagespeed_mobile",
           "tech_stack", "ad_pixels", "website_observations", "social_links_if_public", "service_fit_tags", "score", "priority_band",
           "score_reasons", "recommended_sanna_service", "outreach_subject", "outreach_body", "whatsapp_draft", "call_script",
           "social_dm_draft", "outreach_status", "call_outcome", "email_sent_at", "sequence_step", "owner", "next_follow_up_date", "notes"]


def _cell(lead, col):
    v = getattr(lead, col)
    if col == "website_observations":
        return "; ".join(o["text"] for o in v or [])
    if col == "score_reasons":
        return "; ".join(f"{r['criterion']} {r['points']}/{r['max']}: {r['why']}" for r in v or [])
    if isinstance(v, list):
        return ", ".join(map(str, v))
    return "" if v is None else str(v)


def to_csv(leads) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(COLUMNS)
    for l in leads:
        w.writerow([_cell(l, c) for c in COLUMNS])
    return buf.getvalue().encode("utf-8-sig")


def to_xlsx(leads) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Leads"
    ws.append(COLUMNS)
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="4F46E5")
    for l in leads:
        ws.append([_cell(l, c) for c in COLUMNS])
    ws.freeze_panes = "B2"
    for i, col in enumerate(COLUMNS, 1):
        ws.column_dimensions[ws.cell(1, i).column_letter].width = 40 if "url" in col or col in ("company_name", "outreach_body") else 20
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
