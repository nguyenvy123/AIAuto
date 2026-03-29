import json

def build_user_message(parsed_doc: dict) -> str:
    lines = [
        f"Loại tài liệu: {parsed_doc['type']}",
        f"File: {parsed_doc['source']}",
        "",
        "Nội dung tài liệu:",
    ]
    for section in parsed_doc.get("sections", []):
        lines.append(f"\n## {section['title']}")
        lines.append(section["content"])
    return "\n".join(lines)
