import cognee
from cognee.api.v1 import remember, recall

def test_cognee():
    try:
        print("Cognee version:", cognee.__version__)
        
        # Use the correct API functions
        remember_result = remember("test_session", "This is a test content")
        print(f"Remember result: {remember_result}")
        
        recalled_data = recall("test_session")
        print(f"Recalled data: {recalled_data}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

test_cognee()