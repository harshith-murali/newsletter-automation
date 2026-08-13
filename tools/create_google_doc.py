#!/usr/bin/env python3
"""
Create a formatted Google Doc from a structured newsletter JSON spec, with
inline infographic images uploaded and embedded.

Usage:
    python tools/create_google_doc.py --input newsletter.json

Input JSON schema:
{
  "title": "Newsletter title (also becomes the Doc name)",
  "blocks": [
    {"type": "heading1", "text": "Section title"},
    {"type": "heading2", "text": "Subsection title"},
    {"type": "paragraph", "text": "Body text..."},
    {"type": "bullet", "text": "Bullet point"},
    {"type": "image", "path": ".tmp/chart.png"}
  ]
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

HEADING_STYLES = {
    "heading1": "HEADING_1",
    "heading2": "HEADING_2",
    "heading3": "HEADING_3",
}


def create_doc(docs_service, title):
    doc = docs_service.documents().create(body={"title": title}).execute()
    return doc["documentId"]


def upload_image(drive_service, path):
    file_metadata = {"name": path.split("/")[-1]}
    media = MediaFileUpload(path, mimetype="image/png")
    uploaded = drive_service.files().create(
        body=file_metadata, media_body=media, fields="id"
    ).execute()
    file_id = uploaded["id"]
    drive_service.permissions().create(
        fileId=file_id, body={"role": "reader", "type": "anyone"}
    ).execute()
    return f"https://drive.google.com/uc?id={file_id}"


def build_requests(blocks, drive_service):
    """Build Docs API batchUpdate requests. Text is inserted at index 1 repeatedly
    (each insert pushes prior content down), so blocks are processed in order and
    requests are issued one batch per block to keep index math simple."""
    requests = []
    for block in blocks:
        btype = block["type"]
        index = 1  # always insert at the doc start; end result reads in block order
        if btype in HEADING_STYLES:
            text = block["text"] + "\n"
            requests.append({"insertText": {"location": {"index": index}, "text": text}})
            requests.append({
                "updateParagraphStyle": {
                    "range": {"startIndex": index, "endIndex": index + len(text)},
                    "paragraphStyle": {"namedStyleType": HEADING_STYLES[btype]},
                    "fields": "namedStyleType",
                }
            })
        elif btype == "paragraph":
            text = block["text"] + "\n\n"
            requests.append({"insertText": {"location": {"index": index}, "text": text}})
        elif btype == "bullet":
            text = block["text"] + "\n"
            requests.append({"insertText": {"location": {"index": index}, "text": text}})
            requests.append({
                "createParagraphBullets": {
                    "range": {"startIndex": index, "endIndex": index + len(text)},
                    "bulletPreset": "BULLET_DISC_CIRCLE_SQUARE",
                }
            })
        elif btype == "image":
            image_url = upload_image(drive_service, block["path"])
            requests.append({
                "insertInlineImage": {
                    "location": {"index": index},
                    "uri": image_url,
                    "objectSize": {
                        "height": {"magnitude": 300, "unit": "PT"},
                        "width": {"magnitude": 400, "unit": "PT"},
                    },
                }
            })
            requests.append({"insertText": {"location": {"index": index}, "text": "\n"}})
        else:
            raise ValueError(f"Unknown block type: {btype!r}")
    return requests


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

    # Reverse block order since each insert happens at index 1 (pushes content down).
    requests = build_requests(list(reversed(spec["blocks"])), drive_service)

    if requests:
        docs_service.documents().batchUpdate(
            documentId=doc_id, body={"requests": requests}
        ).execute()

    url = f"https://docs.google.com/document/d/{doc_id}/edit"
    print(url)


if __name__ == "__main__":
    main()
