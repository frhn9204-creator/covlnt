import asyncio
import os
import cognee

async def ingest_sessions_to_cognee():
    # Get all session files
    project_dir = os.path.dirname(os.path.abspath(__file__))
    sessions_dir = os.path.join(project_dir, "sessions_clean")
    session_files = sorted([f for f in os.listdir(sessions_dir) if f.endswith(".md")])

    print(f"Found {len(session_files)} session files to ingest\n")

    for i, session_file in enumerate(session_files, 1):
        file_path = os.path.join(sessions_dir, session_file)

        # Read the session content
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # Remove the header line (first line) which contains the file path
        # This prevents Cognee from extracting it as the dataset name
        lines = content.split('\n')
        if lines:
            # Keep everything except the first line (the header)
            sanitized_content = '\n'.join(lines[1:]) if len(lines) > 1 else content
        else:
            sanitized_content = content

        # Create a safe dataset name from the filename
        safe_dataset_name = session_file.replace(" ", "_").replace(".", "_").replace("-", "_").replace("C--", "C_").replace("Downloads", "Downloads_")

        print(f"[{i}/{len(session_files)}] Processing: {session_file}")
        print(f"  Dataset name: {safe_dataset_name}")
        print(f"  File size: {len(content)} bytes")
        print(f"  Sanitized size: {len(sanitized_content)} bytes")

        try:
            # Add content to Cognee with explicit dataset name
            await cognee.add(sanitized_content, dataset_name=safe_dataset_name, source="session_log", metadata={"source_file": session_file})
            print(f"  [OK] Added to Cognee")

            # Cognify the content (process into knowledge graph)
            await cognee.cognify(sanitized_content)
            print(f"  [OK] Cognified into knowledge graph")

        except Exception as e:
            print(f"  [ERROR] Error: {str(e)[:200]}")
            import traceback
            traceback.print_exc()

        print()

    print("Ingestion complete!")

if __name__ == "__main__":
    asyncio.run(ingest_sessions_to_cognee())
