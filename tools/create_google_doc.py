#!/usr/bin/env python3
"""
Create a magazine-style Google Doc newsletter: dark title banner, a bordered
"watchlist" callout box, two-column body sections via a borderless table, and
a footer. Modeled on a print-style stock newsletter layout.

Usage:
    python tools/create_google_doc.py --input newsletter.json

Input JSON schema:
{
  "title": "Newsletter title (also becomes the Doc name)",
  "banner": {
    "kicker": "Optional small label above the title, e.g. 'WEEKLY WATCH'",
    "subtitle": "One or two sentence intro/hook shown under the title"
  },
  "watchlist": {
    "heading": "e.g. Best Stocks to Watch",
    "items": ["Reliance Industries (RELIANCE)", "Tata Motors (TATAMOTORS)", "..."],
    "image": ".tmp/watchlist_photo.png"   // optional, shown beside the list
  },
  "sections": [
    // Rendered two-per-row in a body table, left-to-right, top-to-bottom.
    {"heading": "Section title", "text": "Body paragraph text..."}
  ],
  "images": [".tmp/chart_1.png", ".tmp/chart_2.png"],  // full-width, shown after sections
  "footer": {
    "read_in_detail": ["Bullet 1", "Bullet 2"],
    "also_like": ["Related item 1", "Related item 2"],
    "source": "Source: Example, 2026"
  }
}

Prints the resulting Google Doc URL on success.
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

from google_auth import get_credentials

# Brand-neutral dark palette echoing the reference template.
BANNER_BG = {"red": 0.08, "green": 0.15, "blue": 0.16}
CALLOUT_BG = {"red": 0.90, "green": 0.93, "blue": 0.92}
WHITE = {"red": 1.0, "green": 1.0, "blue": 1.0}
DARK_TEXT = {"red": 0.1, "green": 0.1, "blue": 0.1}
ACCENT = {"red": 0.11, "green": 0.75, "blue": 0.60}


def create_doc(docs_service, title):
    doc = docs_service.documents().create(body={"title": title}).execute()
    return doc["documentId"]


def get_doc(docs_service, doc_id):
    return docs_service.documents().get(documentId=doc_id).execute()


def end_index(doc):
    return doc["body"]["content"][-1]["endIndex"] - 1


def batch(docs_service, doc_id, requests):
    if requests:
        docs_service.documents().batchUpdate(documentId=doc_id, body={"requests": requests}).execute()


def upload_image(drive_service, path):
    file_metadata = {"name": os.path.basename(path)}
    media = MediaFileUpload(path, mimetype="image/png")
    uploaded = drive_service.files().create(body=file_metadata, media_body=media, fields="id").execute()
    file_id = uploaded["id"]
    drive_service.permissions().create(fileId=file_id, body={"role": "reader", "type": "anyone"}).execute()
    return f"https://drive.google.com/uc?id={file_id}"


def insert_text(doc_id, index, text, style=None, color=None, bold=False, size=None, align=None):
    reqs = [{"insertText": {"location": {"index": index}, "text": text}}]
    end = index + len(text)
    para_fields = []
    para_style = {}
    if style:
        para_style["namedStyleType"] = style
        para_fields.append("namedStyleType")
    if align:
        para_style["alignment"] = align
        para_fields.append("alignment")
    if para_fields:
        reqs.append({"updateParagraphStyle": {
            "range": {"startIndex": index, "endIndex": end},
            "paragraphStyle": para_style,
            "fields": ",".join(para_fields),
        }})
    text_fields = []
    text_style = {}
    if color:
        text_style["foregroundColor"] = {"color": {"rgbColor": color}}
        text_fields.append("foregroundColor")
    if bold:
        text_style["bold"] = True
        text_fields.append("bold")
    if size:
        text_style["fontSize"] = {"magnitude": size, "unit": "PT"}
        text_fields.append("fontSize")
    if text_fields:
        reqs.append({"updateTextStyle": {
            "range": {"startIndex": index, "endIndex": end},
            "textStyle": text_style,
            "fields": ",".join(text_fields),
        }})
    return reqs, end


def shade_paragraph_range(start, end, color):
    return [{"updateParagraphStyle": {
        "range": {"startIndex": start, "endIndex": end},
        "paragraphStyle": {"shading": {"backgroundColor": {"color": {"rgbColor": color}}}},
        "fields": "shading",
    }}]


def build_banner(docs_service, doc_id, title, banner):
    doc = get_doc(docs_service, doc_id)
    idx = end_index(doc)
    start = idx
    reqs = []
    if banner.get("kicker"):
        r, idx = insert_text(doc_id, idx, banner["kicker"].upper() + "\n", color=ACCENT, bold=True, size=11)
        reqs += r
    r, idx = insert_text(doc_id, idx, title + "\n", style="TITLE", color=WHITE, bold=True, size=28)
    reqs += r
    if banner.get("subtitle"):
        r, idx = insert_text(doc_id, idx, banner["subtitle"] + "\n", color=WHITE, size=12)
        reqs += r
    reqs += shade_paragraph_range(start, idx, BANNER_BG)
    batch(docs_service, doc_id, reqs)
    # blank spacer line after the banner
    doc = get_doc(docs_service, doc_id)
    idx = end_index(doc)
    batch(docs_service, doc_id, [{"insertText": {"location": {"index": idx}, "text": "\n"}}])


def build_watchlist(docs_service, doc_id, drive_service, watchlist):
    doc = get_doc(docs_service, doc_id)
    idx = end_index(doc)
    start = idx
    reqs = []
    r, idx = insert_text(doc_id, idx, watchlist.get("heading", "Watchlist") + "\n", bold=True, size=15, color=DARK_TEXT)
    reqs += r
    for item in watchlist.get("items", []):
        text = item + "\n"
        item_reqs, new_idx = insert_text(doc_id, idx, text, color=DARK_TEXT, size=11)
        reqs += item_reqs
        reqs.append({"createParagraphBullets": {
            "range": {"startIndex": idx, "endIndex": new_idx},
            "bulletPreset": "BULLET_ARROW_DIAMOND_DISC",
        }})
        idx = new_idx
    reqs += shade_paragraph_range(start, idx, CALLOUT_BG)
    batch(docs_service, doc_id, reqs)

    if watchlist.get("image"):
        doc = get_doc(docs_service, doc_id)
        idx = end_index(doc)
        image_url = upload_image(drive_service, watchlist["image"])
        batch(docs_service, doc_id, [{
            "insertInlineImage": {
                "location": {"index": idx},
                "uri": image_url,
                "objectSize": {"height": {"magnitude": 160, "unit": "PT"}, "width": {"magnitude": 240, "unit": "PT"}},
            }
        }])
        doc = get_doc(docs_service, doc_id)
        idx = end_index(doc)
        batch(docs_service, doc_id, [{"insertText": {"location": {"index": idx}, "text": "\n"}}])

    doc = get_doc(docs_service, doc_id)
    idx = end_index(doc)
    batch(docs_service, doc_id, [{"insertText": {"location": {"index": idx}, "text": "\n"}}])


def build_sections(docs_service, doc_id, sections):
    """Two-column body: a borderless NxM table where each cell holds one section."""
    if not sections:
        return
    rows = (len(sections) + 1) // 2
    doc = get_doc(docs_service, doc_id)
    idx = end_index(doc)
    batch(docs_service, doc_id, [{
        "insertTable": {"location": {"index": idx}, "rows": rows, "columns": 2}
    }])

    doc = get_doc(docs_service, doc_id)
    # Locate the table we just inserted (last table in the doc).
    table_el = None
    for el in doc["body"]["content"]:
        if "table" in el:
            table_el = el
    cells = []
    for row in table_el["table"]["tableRows"]:
        for cell in row["tableCells"]:
            cells.append(cell)

    # Apply in reverse cell order so inserting into one cell never shifts the
    # start index of a cell processed later in the loop.
    for i in reversed(range(min(len(sections), len(cells)))):
        section = sections[i]
        cell_index = cells[i]["content"][0]["startIndex"]
        r, new_idx = insert_text(doc_id, cell_index, section["heading"] + "\n", bold=True, size=13, color=DARK_TEXT)
        r2, _ = insert_text(doc_id, new_idx, section["text"] + "\n", size=11, color=DARK_TEXT)
        batch(docs_service, doc_id, r + r2)

    doc = get_doc(docs_service, doc_id)
    idx = end_index(doc)
    batch(docs_service, doc_id, [{"insertText": {"location": {"index": idx}, "text": "\n"}}])


def build_images(docs_service, doc_id, drive_service, image_paths):
    for path in image_paths:
        doc = get_doc(docs_service, doc_id)
        idx = end_index(doc)
        image_url = upload_image(drive_service, path)
        batch(docs_service, doc_id, [{
            "insertInlineImage": {
                "location": {"index": idx},
                "uri": image_url,
                "objectSize": {"height": {"magnitude": 260, "unit": "PT"}, "width": {"magnitude": 380, "unit": "PT"}},
            }
        }])
        doc = get_doc(docs_service, doc_id)
        idx = end_index(doc)
        batch(docs_service, doc_id, [{"insertText": {"location": {"index": idx}, "text": "\n\n"}}])


def build_footer(docs_service, doc_id, footer):
    if not footer:
        return
    doc = get_doc(docs_service, doc_id)
    idx = end_index(doc)
    start = idx
    reqs = []

    if footer.get("read_in_detail"):
        r, idx = insert_text(doc_id, idx, "Read in Detail\n", bold=True, size=13, color=DARK_TEXT)
        reqs += r
        for item in footer["read_in_detail"]:
            text = item + "\n"
            item_reqs, new_idx = insert_text(doc_id, idx, text, size=11, color=DARK_TEXT)
            reqs += item_reqs
            reqs.append({"createParagraphBullets": {
                "range": {"startIndex": idx, "endIndex": new_idx},
                "bulletPreset": "BULLET_DISC_CIRCLE_SQUARE",
            }})
            idx = new_idx

    if footer.get("also_like"):
        r, idx = insert_text(doc_id, idx, "You May Also Like\n", bold=True, size=13, color=DARK_TEXT)
        reqs += r
        for item in footer["also_like"]:
            text = item + "\n"
            item_reqs, new_idx = insert_text(doc_id, idx, text, size=11, color=DARK_TEXT)
            reqs += item_reqs
            reqs.append({"createParagraphBullets": {
                "range": {"startIndex": idx, "endIndex": new_idx},
                "bulletPreset": "BULLET_DISC_CIRCLE_SQUARE",
            }})
            idx = new_idx

    if footer.get("source"):
        r, idx = insert_text(doc_id, idx, footer["source"] + "\n", size=9, color={"red": 0.5, "green": 0.5, "blue": 0.5})
        reqs += r

    reqs += shade_paragraph_range(start, idx, CALLOUT_BG)
    batch(docs_service, doc_id, reqs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, help="Path to newsletter JSON spec")
    args = parser.parse_args()

    with open(args.input) as f:
        spec = json.load(f)

    creds = get_credentials()
    docs_service = build("docs", "v1", credentials=creds)
    drive_service = build("drive", "v3", credentials=creds)

    doc_id = create_doc(docs_service, spec["title"])

    if spec.get("banner"):
        build_banner(docs_service, doc_id, spec["title"], spec["banner"])
    if spec.get("watchlist"):
        build_watchlist(docs_service, doc_id, drive_service, spec["watchlist"])
    if spec.get("sections"):
        build_sections(docs_service, doc_id, spec["sections"])
    if spec.get("images"):
        build_images(docs_service, doc_id, drive_service, spec["images"])
    if spec.get("footer"):
        build_footer(docs_service, doc_id, spec["footer"])

    url = f"https://docs.google.com/document/d/{doc_id}/edit"
    print(url)


if __name__ == "__main__":
    main()
