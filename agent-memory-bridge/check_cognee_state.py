"""Check what data exists in Cognee database."""
import asyncio
import cognee

async def run():
    print("=== Listing all datasets ===")
    try:
        # Try different approaches to list datasets
        from cognee.infrastructure.databases.relational import get_relational_db_client

        client = get_relational_db_client()
        result = await client.execute_query("SELECT name, created_at FROM datasets ORDER BY created_at DESC")
        print(f"Datasets found: {result}")
    except Exception as e:
        print(f"Error listing datasets: {e}")

    print("\n=== Checking nodes/edges ===")
    try:
        from cognee.infrastructure.databases.relational import get_relational_db_client

        client = get_relational_db_client()

        # Check nodes
        nodes_result = await client.execute_query("SELECT COUNT(*) as count FROM nodes")
        print(f"Nodes: {nodes_result}")

        # Check edges
        edges_result = await client.execute_query("SELECT COUNT(*) as count FROM edges")
        print(f"Edges: {edges_result}")

        # Check documents
        docs_result = await client.execute_query("SELECT COUNT(*) as count FROM documents")
        print(f"Documents: {docs_result}")
    except Exception as e:
        print(f"Error checking nodes/edges: {e}")
        import traceback
        traceback.print_exc()

    print("\n=== Done ===")

if __name__ == "__main__":
    asyncio.run(run())
