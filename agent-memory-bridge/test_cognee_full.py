"""Full Cognee test: ingest sessions_clean data, cognify, then search with INSIGHTS."""
import asyncio
import os
import cognee

# Skip LLM connection test (Ollama qwen3.5:4b is too slow for 30s timeout)
os.environ["COGNEE_SKIP_CONNECTION_TEST"] = "true"
os.environ["LLM_TIMEOUT"] = "120"

DATASET_NAME = "sessions_data"

async def run():
    print("=== Step 1: Adding data from sessions_clean ===")
    data_dir = os.path.join(os.path.dirname(__file__), "sessions_clean")

    if not os.path.isdir(data_dir):
        print(f"ERROR: Directory not found: {data_dir}")
        return

    files = [f for f in os.listdir(data_dir) if f.endswith((".txt", ".md", ".json"))]
    print(f"Found {len(files)} files to ingest")

    for f in files:
        filepath = os.path.join(data_dir, f)
        print(f"  Adding: {f}")
        await cognee.add(filepath, dataset_name=DATASET_NAME)

    print("\n=== Step 2: Running cognify ===")
    try:
        result = await cognee.cognify(dataset_name=DATASET_NAME)
        print(f"Cognify result: {result}")
    except Exception as e:
        print(f"Cognify error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()

    print("\n=== Step 3: Searching with INSIGHTS (no LLM answer generation) ===")
    queries = ["session", "Agent Memory Bridge", "clear-lobster"]

    for q in queries:
        print(f"\nSearching for '{q}'...")
        try:
            # Use INSIGHTS to skip LLM answer generation
            results = await cognee.search(q, dataset_name=DATASET_NAME, query_type="INSIGHTS")
            print(f"  Found {len(results)} results")
            for i, r in enumerate(results[:3]):
                text = str(r)[:200] if r else "empty"
                print(f"  [{i+1}] {text}")
        except Exception as e:
            print(f"  Error: {type(e).__name__}: {e}")

    print("\n=== Done ===")

if __name__ == "__main__":
    asyncio.run(run())
