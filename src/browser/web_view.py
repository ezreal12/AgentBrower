#!/usr/bin/env python3
"""
AgentBrowser - Web View Component
Qt WebEngine based web view with enhanced functionality.
"""

from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtCore import QUrl, Signal
from PySide6.QtWidgets import QWidget


class CustomWebEnginePage(QWebEnginePage):
    """Custom QWebEnginePage with enhanced features"""
    
    console_message_received = Signal(str, int, str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_page()
    
    def setup_page(self):
        """Setup page configurations"""
        # Enable developer tools
        self.settings().setAttribute(
            self.settings().WebAttribute.LocalStorageEnabled, True
        )
        self.settings().setAttribute(
            self.settings().WebAttribute.JavascriptEnabled, True
        )
    
    def javaScriptConsoleMessage(self, level, message, line_number, source_id):
        """Handle JavaScript console messages"""
        level_str = {
            0: "INFO",
            1: "WARNING", 
            2: "ERROR"
        }.get(level, "UNKNOWN")
        
        # Enhanced console logging with timestamp
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        console_msg = f"[{timestamp}] JS-{level_str}: {message} (Line: {line_number}, Source: {source_id})"
        
        # Print to terminal for debugging
        print(f"🌐 {console_msg}")
        
        self.console_message_received.emit(console_msg, level, source_id)
        
        # Call parent implementation
        super().javaScriptConsoleMessage(level, message, line_number, source_id)


class CustomWebEngineView(QWebEngineView):
    """Custom QWebEngineView with enhanced browser functionality"""
    
    page_loaded = Signal(bool)
    url_changed = Signal(QUrl)
    title_changed = Signal(str)
    loading_progress = Signal(int)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_view()
        self.connect_signals()
    
    def setup_view(self):
        """Setup the web view with custom page"""
        custom_page = CustomWebEnginePage(self)
        self.setPage(custom_page)
        
        # Default URL
        self.setUrl(QUrl("about:blank"))
    
    def connect_signals(self):
        """Connect internal signals to external signals"""
        self.loadFinished.connect(self.page_loaded.emit)
        self.urlChanged.connect(self.url_changed.emit)
        self.titleChanged.connect(self.title_changed.emit)
        self.loadProgress.connect(self.loading_progress.emit)
        
        # Connect console messages
        if hasattr(self.page(), 'console_message_received'):
            self.page().console_message_received.connect(self.on_console_message)
    
    def on_console_message(self, message, level, source):
        """Handle console messages from the web page"""
        print(f"WebEngine Console: {message}")
    
    def navigate_to_url(self, url):
        """Navigate to a specific URL"""
        import datetime
        timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        print(f"🌐 [{timestamp}] WEB-ACTION: Navigating to URL: {url}")
        
        if isinstance(url, str):
            # Handle file URLs properly
            if url.startswith('file://'):
                print(f"🌐 [{timestamp}] WEB-DEBUG: Processing file URL: {url}")
                # Extract the file path from file:// URL
                file_path = url[7:]  # Remove 'file://' prefix
                url_obj = QUrl.fromLocalFile(file_path)
                print(f"🌐 [{timestamp}] WEB-DEBUG: File path extracted: {file_path}")
            elif not url.startswith(('http://', 'https://', 'file://')):
                print(f"🌐 [{timestamp}] WEB-DEBUG: Adding https:// prefix to: {url}")
                url = 'https://' + url
                url_obj = QUrl(url)
            else:
                url_obj = QUrl(url)
        else:
            url_obj = url
        
        print(f"🌐 [{timestamp}] WEB-DEBUG: Final URL object: {url_obj.toString()}")
        print(f"🌐 [{timestamp}] WEB-DEBUG: URL is valid: {url_obj.isValid()}")
        
        self.setUrl(url_obj)
    
    def get_current_url(self):
        """Get current URL as string"""
        return self.url().toString()
    
    def get_current_title(self):
        """Get current page title"""
        return self.title()
    
    def reload_page(self):
        """Reload the current page"""
        self.reload()
    
    def go_back(self):
        """Go back in history"""
        self.back()
    
    def go_forward(self):
        """Go forward in history"""
        self.forward()
    
    def can_go_back(self):
        """Check if can go back"""
        return self.history().canGoBack()
    
    def can_go_forward(self):
        """Check if can go forward"""
        return self.history().canGoForward()
