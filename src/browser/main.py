#!/usr/bin/env python3
"""
AgentBrowser - Phase 1: Complete Browser Implementation
Main entry point for the AgentBrowser application with full browser functionality.
"""

import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from .main_window import MainWindow


def main():
    """Main function to run the AgentBrowser application"""
    # Enable high DPI support
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    
    app = QApplication(sys.argv)
    app.setApplicationName("AgentBrowser")
    app.setOrganizationName("AgentBrowser Dev")
    app.setApplicationVersion("1.0.0-Phase1")
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
