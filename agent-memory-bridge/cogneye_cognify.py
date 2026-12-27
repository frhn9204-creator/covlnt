"""Run Cognee cognify to process the ingested sessions"""
import asyncio
import cognee

async def run_cognify():
    """Process the ingested data into a knowledge graph"""
    print("Running Cognee cognify to process data...")

    # Run cognify on the main dataset
    await cognee.cognify("main_dataset")

    print("✅ Cognee cognify completed successfully!")

if __name__ == "__main__":
    asyncio.run(run_cognify())
