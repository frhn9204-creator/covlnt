import os
import json
import glob

SOURCE_DIR = r"C:\Users\farha\.claude\projects"
PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "sessions_clean")

def parse_session_file(filepath):
    messages = []
    first_timestamp = None
    
    with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                data = json.loads(line)
            except Exception:
                continue
            
            ts = data.get("timestamp")
            if ts and not first_timestamp:
                first_timestamp = str(ts).split("T")[0]
            
            entry_type = data.get("type")
            if entry_type not in ("user", "assistant"):
                continue
            
            msg = data.get("message")
            if not isinstance(msg, dict):
                continue
            
            role = "User" if entry_type == "user" else "Assistant"
            content = msg.get("content")
            text_parts = []
            
            if isinstance(content, str):
                if content.strip():
                    text_parts.append(content.strip())
            elif isinstance(content, list):
                for item in content:
                    if isinstance(item, dict):
                        if item.get("type") == "text" and item.get("text"):
                            text_parts.append(item.get("text").strip())
            
            if text_parts:
                full_text = "\n\n".join(text_parts)
                messages.append((role, full_text))
                
    return first_timestamp, messages

def convert_all_sessions():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Target jsonl files strictly inside subfolders of C:\Users\farha\.claude\projects
    jsonl_files = glob.glob(os.path.join(SOURCE_DIR, "*", "*.jsonl"))
    
    converted_count = 0
    sample_file_path = None
    
    for filepath in jsonl_files:
        project_name = os.path.basename(os.path.dirname(filepath))
        original_filename = os.path.basename(filepath)
        
        session_date, messages = parse_session_file(filepath)
        
        if not messages:
            continue  # Skip empty sessions
            
        session_date = session_date or "Unknown Date"
        
        md_lines = [
            f"# Project: {project_name}",
            f"Date: {session_date}",
            f"File: {original_filename}",
            "",
            "---",
            ""
        ]
        
        for role, text in messages:
            md_lines.append(f"## {role}\n\n{text}\n")
            
        output_filename = f"{project_name}_{os.path.splitext(original_filename)[0]}.md"
        output_filepath = os.path.join(OUTPUT_DIR, output_filename)
        
        with open(output_filepath, "w", encoding="utf-8") as out_f:
            out_f.write("\n".join(md_lines))
            
        converted_count += 1
        if not sample_file_path:
            sample_file_path = output_filepath
            
    print(f"Total files converted: {converted_count}")
    if sample_file_path:
        print(f"Sample file: {sample_file_path}\n")
        with open(sample_file_path, "r", encoding="utf-8") as s_f:
            lines = s_f.readlines()[:30]
            print("--- First 30 lines of sample output ---")
            print("".join(lines))

if __name__ == "__main__":
    convert_all_sessions()
