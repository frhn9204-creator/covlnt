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

        # Create a safe dataset name from the filename
        safe_dataset_name = session_file.replace(" ", "_").replace(".", "_").replace("-", "_").replace("C--", "C_").replace("Downloads", "Downloads_")

        print(f"[{i}/{len(session_files)}] Processing: {session_file}")
        print(f"  Dataset name: {safe_dataset_name}")
        print(f"  File size: {len(content)} bytes")

        try:
            # Create a dataset with the safe name
            dataset = await cognee.api.v1.datasets.create_dataset(safe_dataset_name)
            print(f"  Created dataset: {dataset.name}")

            # Add content to the dataset
            await cognee.api.v1.datasets.add_data(dataset.name, content, source="session_log", metadata={"source_file": session_file})
            print(f"  Added data to dataset")

            # Cognify the dataset (process into knowledge graph)
            await cognee.cognify(datasets=[dataset.name])
            print(f"  Cognified dataset")

            print(f"  [OK] Dataset '{dataset.name}' processed successfully")

        except Exception as e:
            print(f"  [ERROR] Error: {str(e)[:200]}")
            import traceback
            traceback.print_exc()

        print()

    print("Ingestion complete!")

if __name__ == "__main__":
    asyncio.run(ingest_sessions_to_cognee())