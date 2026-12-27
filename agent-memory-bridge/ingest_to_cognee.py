import asyncio
import os
import cognee
from cognee.infrastructure.llm import get_llm_config

async def ingest_sessions_to_cognee():
    # Get LLM config from environment variables
    llm_config = get_llm_config()
    print(f"LLM Provider: {llm_config.llm_provider}")
    print(f"LLM Model: {llm_config.llm_model}")
    print(f"LLM Endpoint: {llm_config.llm_endpoint}")
    print(f"LLM API Key present: {bool(llm_config.llm_api_key)}")
    print()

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

        print(f"[{i}/{len(session_files)}] Processing: {session_file}")
        print(f"  File size: {len(content)} bytes")

        try:
            # Add content to Cognee (await coroutine)
            await cognee.add(content, source="session_log", metadata={"source_file": session_file})
            print(f"  [OK] Added to Cognee")

            # Cognify the content (process into knowledge graph)
            await cognee.cognify(content)
            print(f"  [OK] Cognified into knowledge graph")

        except Exception as e:
            print(f"  [ERROR] Error: {e}")
            import traceback
            traceback.print_exc()

        print()

    print("Ingestion complete!")

if __name__ == "__main__":
    asyncio.run(ingest_sessions_to_cognee())
