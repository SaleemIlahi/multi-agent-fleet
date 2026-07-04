import os
import json
import re
import hashlib
from pathlib import Path
from email import message_from_string
from pypdf import PdfReader
from src.models import sha

def parse_kv_text(text: str) -> dict:
    """Helper to parse key-value lines from EML body or PDF text."""
    data = {}
    lines = text.strip().split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            continue
        # Match standard key: value
        match = re.match(r"^([\w\s\-]+):\s*(.*)$", line)
        if match:
            k = match.group(1).strip().lower()
            v = match.group(2).strip()
            
            # Map common schema drift terms
            if k == "id" or k == "work request id" or k == "identifier":
                data["id"] = v
            elif k in ("owner", "assignee", "user"):
                data["owner"] = v
            elif k in ("deadline", "date", "due_date", "due"):
                data["deadline"] = v
            elif k in ("amount", "value", "val", "cost", "price"):
                # Track schema drift explicitly if renamed
                data["amount_field_name"] = k
                if v.lower() in ("null", "none", "", "tbd"):
                    data["amount"] = None
                else:
                    try:
                        # Strip currency symbols and commas if present
                        v_clean = re.sub(r"[^\d\.]", "", v)
                        data["amount"] = float(v_clean) if "." in v_clean else int(v_clean)
                    except ValueError:
                        data["amount"] = v
            elif k in ("category", "type"):
                data["category"] = v
            elif k in ("version", "ver"):
                try:
                    data["version"] = int(v)
                except ValueError:
                    data["version"] = v
            elif k in ("notes", "memo", "description"):
                data["notes"] = v
    return data

def parse_eml(file_path: Path) -> dict:
    content = file_path.read_text(encoding="utf-8")
    msg = message_from_string(content)
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            if part.get_content_type() == "text/plain":
                body = part.get_payload(decode=True).decode("utf-8")
                break
    else:
        body = msg.get_payload(decode=True).decode("utf-8")
        
    data = parse_kv_text(body)
    data["source_format"] = "eml"
    data["source_version_hash"] = "sha256:" + hashlib.sha256(content.encode("utf-8")).hexdigest()
    return data

def parse_pdf(file_path: Path) -> dict:
    reader = PdfReader(str(file_path))
    text = ""
    for page in reader.pages:
        text += page.extract_text() or ""
        
    data = parse_kv_text(text)
    data["source_format"] = "pdf"
    data["source_version_hash"] = "sha256:" + hashlib.sha256(file_path.read_bytes()).hexdigest()
    return data

def load_all_records(seed_dir: str) -> list:
    """Loads all records from seed directory, resolving schemas and versions."""
    base_path = Path(seed_dir)
    records = []
    
    # 1. Load from feed.json
    feed_path = base_path / "feed.json"
    if feed_path.exists():
        try:
            feed_data = json.loads(feed_path.read_text(encoding="utf-8"))
            # Hash feed.json entries individually
            for entry in feed_data:
                entry_copy = entry.copy()
                entry_copy["source_format"] = "feed"
                entry_copy["source_version_hash"] = sha(entry)
                records.append(entry_copy)
        except Exception as e:
            print(f"Error parsing feed.json: {e}")
            
    # 2. Load from inbox directory
    inbox_path = base_path / "inbox"
    if inbox_path.exists() and inbox_path.is_dir():
        for filename in os.listdir(inbox_path):
            file_path = inbox_path / filename
            if filename.endswith(".eml"):
                try:
                    records.append(parse_eml(file_path))
                except Exception as e:
                    print(f"Error parsing EML {filename}: {e}")
            elif filename.endswith(".pdf"):
                try:
                    records.append(parse_pdf(file_path))
                except Exception as e:
                    print(f"Error parsing PDF {filename}: {e}")
                    
    # 3. Handle versioning (SUPERSEDED_VERSION)
    # Group records by ID
    grouped = {}
    for r in records:
        rid = r.get("id")
        if not rid:
            continue
        grouped.setdefault(rid, []).append(r)
        
    resolved_records = []
    for rid, group in grouped.items():
        if len(group) == 1:
            resolved_records.append(group[0])
        else:
            # Sort by version descending. If version is not an int, default to 0.
            def get_version(rec):
                v = rec.get("version", 1)
                try:
                    return int(v)
                except (ValueError, TypeError):
                    return 0
            
            group.sort(key=get_version, reverse=True)
            # Latest version is processed; older versions are logged separately in audit
            latest = group[0].copy()
            superseded = []
            for old in group[1:]:
                superseded.append({
                    "version": old.get("version", 1),
                    "source_format": old.get("source_format"),
                    "source_version_hash": old.get("source_version_hash"),
                })
            if superseded:
                latest["superseded_versions"] = superseded
            resolved_records.append(latest)
                
    return resolved_records
