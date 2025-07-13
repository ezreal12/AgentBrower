#!/usr/bin/env python3
"""
AgentBrowser - Phase 1: Complete Browser Implementation
Main entry point for the AgentBrowser application with full browser functionality.
"""

import sys
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from .main_window import MainWindow


def setup_debugging_environment():
    """Setup debugging environment variables for comprehensive logging"""
    # Enable JavaScript console logging
    os.environ["QT_LOGGING_RULES"] = "js.debug=true"
    
    # Enable Chromium debugging flags
    chromium_flags = [
        "--enable-logging",
        "--log-level=0",  # Show all log levels (info and above)
        "--v=1",          # Verbose logging level 1
        "--remote-debugging-port=9222",  # Enable DevTools
        "--remote-allow-origins=*",      # Allow all origins for DevTools
        "--disable-web-security",        # Allow local file access
        "--allow-file-access-from-files" # Allow file:// access
    ]
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = " ".join(chromium_flags)
    
    # Enable remote debugging
    os.environ["QTWEBENGINE_REMOTE_DEBUGGING"] = "9222"
    
    print("🔧 [DEBUG] Environment variables set:")
    print(f"🔧 [DEBUG] QT_LOGGING_RULES: {os.environ.get('QT_LOGGING_RULES')}")
    print(f"🔧 [DEBUG] QTWEBENGINE_CHROMIUM_FLAGS: {os.environ.get('QTWEBENGINE_CHROMIUM_FLAGS')}")
    print(f"🔧 [DEBUG] QTWEBENGINE_REMOTE_DEBUGGING: {os.environ.get('QTWEBENGINE_REMOTE_DEBUGGING')}")
    print("🔧 [DEBUG] DevTools available at: http://localhost:9222")


def main():
    """Main function to run the AgentBrowser application"""
    # Setup debugging environment first
    setup_debugging_environment()
    
    # Enable high DPI support
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    app.setApplicationName("AgentBrowser")
    app.setOrganizationName("AgentBrowser Dev")
    app.setApplicationVersion("1.0.0-Phase3")
    
    print("🚀 [STARTUP] AgentBrowser starting...")
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    print("🚀 [STARTUP] Main window created and shown")
    
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
