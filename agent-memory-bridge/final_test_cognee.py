import subprocess
import sys
import os

def install_cognee():
    try:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', '--user', 'cognee'])
        print("Cognee installed successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Failed to install Cognee: {e}")

def verify_cognee():
    try:
        # Add user site-packages to the path
        user_site_packages = os.path.join(os.path.expandvars('%%APPDATA%%'), 'Python', 'Python312', 'site-packages')
        sys.path.insert(0, user_site_packages)
        
        import cognee
        print("Cognee imported successfully!")
        
        # Test basic functionality
        from cognee.modules.search.types import SearchType
        import asyncio
        
        async def test_search():
            try:
                results = await cognee.search("test", query_type=SearchType.CHUNKS)
                print(f"Search results: {len(results)} found")
            except Exception as e:
                print(f"Error during search: {e}")
        
        asyncio.run(test_search())
        
    except ImportError as e:
        print(f"Failed to import Cognee: {e}")

if __name__ == "__main__":
    install_cognee()
    verify_cognee()