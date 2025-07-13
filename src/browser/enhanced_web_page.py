"""
Enhanced QWebEnginePage with JavaScript console message capture
"""

from PySide6.QtWebEngineCore import QWebEnginePage
from PySide6.QtCore import QUrl
import logging

# Setup logging for WebEngine messages
webengine_logger = logging.getLogger("WebEngine")
webengine_logger.setLevel(logging.DEBUG)

def webengine_log(message, level="INFO"):
    """Log WebEngine messages with emoji and timestamp"""
    import datetime
    timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
    emoji = "🌐"
    
    if level == "DEBUG":
        webengine_logger.debug(f"{timestamp} {emoji} {message}")
    elif level == "INFO":
        webengine_logger.info(f"{timestamp} {emoji} {message}")
    elif level == "WARNING":
        webengine_logger.warning(f"{timestamp} {emoji} {message}")
    elif level == "ERROR":
        webengine_logger.error(f"{timestamp} {emoji} {message}")
    else:
        webengine_logger.info(f"{timestamp} {emoji} {message}")


class EnhancedWebEnginePage(QWebEnginePage):
    """Enhanced QWebEnginePage with comprehensive logging and debugging"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        webengine_log("=== Enhanced WebEngine Page Created ===", "INFO")
        webengine_log(f"Page object: {self}", "DEBUG")
        webengine_log(f"Parent: {parent}", "DEBUG")
        
        # Connect page signals for monitoring
        self.loadStarted.connect(self._on_load_started)
        self.loadProgress.connect(self._on_load_progress)
        self.loadFinished.connect(self._on_load_finished)
        self.urlChanged.connect(self._on_url_changed)
        self.titleChanged.connect(self._on_title_changed)
        
        webengine_log("✅ Page signals connected", "SUCCESS")
    
    def javaScriptConsoleMessage(self, level, message, lineNumber, sourceID):
        """Override to capture all JavaScript console messages"""
        # Map Qt log levels to our logging levels
        level_map = {
            QWebEnginePage.JavaScriptConsoleMessageLevel.InfoMessageLevel: "INFO",
            QWebEnginePage.JavaScriptConsoleMessageLevel.WarningMessageLevel: "WARNING", 
            QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel: "ERROR"
        }
        
        log_level = level_map.get(level, "INFO")
        
        # Format the message with source information
        if sourceID and lineNumber > 0:
            formatted_message = f"JS Console [{log_level}] {message} (Line {lineNumber} in {sourceID})"
        else:
            formatted_message = f"JS Console [{log_level}] {message}"
        
        webengine_log(formatted_message, log_level)
        
        # Call parent implementation
        super().javaScriptConsoleMessage(level, message, lineNumber, sourceID)
    
    def _on_load_started(self):
        """Handle page load started"""
        webengine_log("🚀 Page load started", "INFO")
        webengine_log(f"Current URL: {self.url().toString()}", "DEBUG")
    
    def _on_load_progress(self, progress):
        """Handle page load progress"""
        if progress % 25 == 0:  # Log every 25% to avoid spam
            webengine_log(f"📊 Load progress: {progress}%", "DEBUG")
    
    def _on_load_finished(self, success):
        """Handle page load finished"""
        if success:
            webengine_log("✅ Page load finished successfully", "SUCCESS")
        else:
            webengine_log("❌ Page load failed", "ERROR")
        
        webengine_log(f"Final URL: {self.url().toString()}", "DEBUG")
        webengine_log(f"Page title: {self.title()}", "DEBUG")
    
    def _on_url_changed(self, url):
        """Handle URL changes"""
        webengine_log(f"🔗 URL changed to: {url.toString()}", "INFO")
    
    def _on_title_changed(self, title):
        """Handle title changes"""
        webengine_log(f"📄 Page title changed to: {title}", "DEBUG")
    
    def runJavaScript(self, script, callback=None):
        """Override runJavaScript to add logging"""
        webengine_log("🔧 Executing JavaScript code", "ACTION")
        webengine_log(f"Script length: {len(script)} characters", "DEBUG")
        
        # Log first few lines of script for debugging
        script_lines = script.split('\n')[:5]
        for i, line in enumerate(script_lines):
            if line.strip():
                webengine_log(f"  Line {i+1}: {line.strip()[:100]}{'...' if len(line.strip()) > 100 else ''}", "DEBUG")
        
        if callback:
            def enhanced_callback(result):
                webengine_log(f"✅ JavaScript execution completed with result: {result}", "SUCCESS")
                callback(result)
            
            super().runJavaScript(script, enhanced_callback)
        else:
            super().runJavaScript(script)
    
    def setWebChannel(self, channel):
        """Override setWebChannel to add logging"""
        webengine_log("🔗 Setting web channel on page", "ACTION")
        webengine_log(f"Channel object: {channel}", "DEBUG")
        
        try:
            super().setWebChannel(channel)
            webengine_log("✅ Web channel set successfully", "SUCCESS")
        except Exception as e:
            webengine_log(f"❌ Error setting web channel: {e}", "ERROR")
            raise
    
    def load(self, url):
        """Override load to add logging"""
        if isinstance(url, str):
            url = QUrl(url)
        
        webengine_log(f"🌐 Loading URL: {url.toString()}", "ACTION")
        webengine_log(f"URL scheme: {url.scheme()}", "DEBUG")
        webengine_log(f"URL host: {url.host()}", "DEBUG")
        webengine_log(f"URL path: {url.path()}", "DEBUG")
        webengine_log(f"URL is valid: {url.isValid()}", "DEBUG")
        webengine_log(f"URL is local file: {url.isLocalFile()}", "DEBUG")
        
        super().load(url)
