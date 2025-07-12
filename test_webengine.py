#!/usr/bin/env python3
"""
Test Qt WebEngine availability
"""

import sys

def test_webengine():
    """Test if Qt WebEngine is available"""
    try:
        from PySide6.QtWebEngineWidgets import QWebEngineView
        from PySide6.QtWidgets import QApplication
        
        # Create application instance
        app = QApplication(sys.argv)
        
        # Try to create WebEngineView
        view = QWebEngineView()
        print("SUCCESS: Qt WebEngine is available!")
        return True
        
    except ImportError as e:
        print(f"ERROR: Qt WebEngine import failed: {e}")
        return False
    except Exception as e:
        print(f"ERROR: Qt WebEngine initialization failed: {e}")
        return False

if __name__ == "__main__":
    success = test_webengine()
    sys.exit(0 if success else 1)
