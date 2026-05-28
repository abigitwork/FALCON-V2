import os
import re
import datetime

# Thread-safe lock to prevent concurrent report updates
import threading
report_lock = threading.Lock()

def parse_devlog(devlog_path):
    if not os.path.exists(devlog_path):
        return []
    with open(devlog_path, 'r', encoding='utf-8', errors='replace') as f:
        content = f.read()
    
    # Split content by '## ['
    raw_blocks = content.split('## [')
    entries = []
    
    for block in raw_blocks[1:]:  # skip first split part which is header
        try:
            # Reconstruct the entry header
            entry_str = '## [' + block
            
            # Match timestamp and title
            match = re.match(r'##\s*\[([^\]]+)\]\s*—\s*(.*)', entry_str)
            if not match:
                continue
            timestamp, title = match.groups()
            timestamp = timestamp.strip()
            title = title.strip()
            
            # Find File
            file_match = re.search(r'\*\*File:\*\*\s*(.*)', block)
            file_val = file_match.group(1).strip() if file_match else "unknown"
            
            # Find What changed
            what_match = re.search(r'\*\*What changed:\*\*\s*(.*)', block)
            what_val = what_match.group(1).strip() if what_match else ""
            
            # Find Why
            why_match = re.search(r'\*\*Why:\*\*\s*(.*)', block)
            why_val = why_match.group(1).strip() if why_match else ""
            
            # Find Status
            status_match = re.search(r'\*\*Status:\*\*\s*(.*)', block)
            status_val = status_match.group(1).strip() if status_match else "DONE"
            
            entries.append({
                "timestamp": timestamp,
                "title": title,
                "file": file_val,
                "what": what_val,
                "why": why_val,
                "status": status_val
            })
        except Exception:
            continue
            
    return entries

def update_report_timestamp():
    with report_lock:
        ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
        report_path = os.path.join(ROOT_DIR, "FALCON_project_report.md")
        devlog_path = os.path.join(ROOT_DIR, "FALCON_devlog.md")
        
        if not os.path.exists(report_path):
            # If the main report file does not exist, we cannot update it yet.
            # (It should be created by the setup process first).
            return
            
        with open(report_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
            
        # 1. Update "Last Updated: [timestamp]" in the header
        new_timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        content = re.sub(
            r'# Last Updated:\s*[^\n]*',
            f'# Last Updated: {new_timestamp}',
            content
        )
        
        # 2. Parse devlog and deduplicate
        entries = parse_devlog(devlog_path)
        
        seen = set()
        deduped = []
        for entry in entries:
            # Deduplication key is based on lowercase title and file name
            key = (entry["title"].lower(), entry["file"].lower())
            if key not in seen:
                seen.add(key)
                deduped.append(entry)
                
        # Format the deduplicated changelog entries chronologically
        changelog_lines = []
        for entry in deduped:
            changelog_lines.append(f"### [{entry['timestamp']}] — {entry['title']}")
            changelog_lines.append(f"- **File:** `{entry['file']}`")
            changelog_lines.append(f"- **What changed:** {entry['what']}")
            changelog_lines.append(f"- **Why:** {entry['why']}")
            changelog_lines.append(f"- **Status:** {entry['status']}\n")
            
        formatted_changelog = "\n" + "\n".join(changelog_lines)
        
        # 3. Inject new changelog into Section 10
        section_10_marker = "## 10. CHANGE LOG SUMMARY"
        section_11_marker = "## 11. CURRENT INTEGRATION STATUS"
        idx = content.find(section_10_marker)
        idx_11 = content.find(section_11_marker)
        if idx != -1:
            if idx_11 != -1:
                content = content[:idx] + section_10_marker + "\n" + formatted_changelog + "\n\n" + content[idx_11:]
            else:
                content = content[:idx] + section_10_marker + "\n" + formatted_changelog
        else:
            content += "\n\n" + section_10_marker + "\n" + formatted_changelog
            
        # Write updated content back
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print(f"[REPORT UPDATE] FALCON_project_report.md updated on {new_timestamp}")

if __name__ == "__main__":
    update_report_timestamp()
