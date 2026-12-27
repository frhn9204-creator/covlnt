"""
Script to verify Cognee installation and basic functionality.
"""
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
        user_site_packages = os.path.join(os.path.expanduser('~'), 'AppData', 'Roaming', 'Python', 'Python312', 'site-packages')
        sys.path.insert(0, user_site_packages)
        import cognee
        print("Cognee imported successfully!")
        return True
    except ImportError:
        print("Failed to import Cognee.")
        return False

if __name__ == "__main__":
    install_cognee()
    success = verify_cognee()
    if success:
        print("All checks passed!")
    else:
        print("Verification failed.")