#!/usr/bin/env python3
"""
AgentBrowser - Refactored Communication Bridge
Simplified and modular QWebChannel bridge implementation.
"""

from PySide6.QtCore import QObject, QTimer
from PySide6.QtWebChannel import QWebChannel
import os
from .python_bridge import PythonBridge, MLRequestHandler, bridge_log


class WebChannelBridge(QObject):
    """Simplified WebChannel bridge with modular design"""
    
    def __init__(self, web_view):
        super().__init__()
        self.web_view = web_view
        self.python_bridge = PythonBridge()
        self.python_bridge.set_web_view(web_view)
        self.ml_handler = MLRequestHandler(self.python_bridge)
        self.channel = None
        self.setup_channel()
    
    def setup_channel(self):
        """Setup QWebChannel and register bridge with detailed logging"""
        try:
            bridge_log("=== QWebChannel Setup Started ===", "INIT")
            
            # Step 1: Create QWebChannel
            bridge_log("Step 1: Creating QWebChannel instance", "ACTION")
            self.channel = QWebChannel()
            bridge_log("✅ QWebChannel created successfully", "SUCCESS")
            
            # Step 2: Set QWebChannel on web page
            bridge_log("Step 2: Setting QWebChannel on web page", "ACTION")
            self.web_view.page().setWebChannel(self.channel)
            bridge_log("✅ QWebChannel set on web page", "SUCCESS")
            
            # Step 3: Register Python bridge
            bridge_log("Step 3: Registering Python bridge object", "ACTION")
            self.channel.registerObject("pythonBridge", self.python_bridge)
            bridge_log("✅ Python bridge registered as 'pythonBridge'", "SUCCESS")
            
            # Step 4: Connect signals for monitoring
            bridge_log("Step 4: Connecting bridge signals", "ACTION")
            self.python_bridge.ml_request_received.connect(self.ml_handler.handle_ml_request)
            bridge_log("✅ Bridge signals connected", "SUCCESS")
            
            # Step 5: Schedule JavaScript injection
            bridge_log("Step 5: Scheduling JavaScript injection (1000ms delay)", "ACTION")
            QTimer.singleShot(1000, self.inject_javascript_bridge)
            
            bridge_log("=== QWebChannel Setup Completed Successfully ===", "SUCCESS")
            
        except Exception as e:
            bridge_log(f"❌ Error setting up channel: {e}", "ERROR")
            raise
    
    def inject_javascript_bridge(self):
        """Inject JavaScript bridge code with QWebChannel inline"""
        bridge_log("=== JavaScript Bridge Injection Started ===", "ACTION")
        
        try:
            # Read QWebChannel JavaScript code
            qwebchannel_path = os.path.join(os.path.dirname(__file__), 'qwebchannel_inline.js')
            with open(qwebchannel_path, 'r', encoding='utf-8') as f:
                qwebchannel_js = f.read()
            
            # Read AgentBridge JavaScript code
            agent_bridge_path = os.path.join(os.path.dirname(__file__), 'agent_bridge.js')
            with open(agent_bridge_path, 'r', encoding='utf-8') as f:
                agent_bridge_js = f.read()
            
            # Combine JavaScript codes
            combined_js = f"""
            // Step 0: Load QWebChannel inline to avoid resource loading issues
            console.log('🔗 === Loading QWebChannel inline ===');
            {qwebchannel_js}
            console.log('🔗 ✅ QWebChannel loaded inline successfully');
            
            // Step 1: Load AgentBridge
            {agent_bridge_js}
            """
            
            # Inject the combined JavaScript
            self.web_view.page().runJavaScript(combined_js, self._on_js_injection_complete)
            bridge_log("JavaScript injection initiated", "ACTION")
            
        except Exception as e:
            bridge_log(f"❌ Error injecting JavaScript: {e}", "ERROR")
    
    def _on_js_injection_complete(self, result):
        """Handle JavaScript injection completion"""
        bridge_log(f"JavaScript injection complete: {result}", "SUCCESS")
    
    def get_bridge(self):
        """Get the Python bridge object"""
        return self.python_bridge


class BridgeManager:
    """Manager class for bridge lifecycle"""
    
    def __init__(self):
        self.bridge = None
        self.web_view = None
    
    def create_bridge(self, web_view):
        """Create and initialize bridge"""
        self.web_view = web_view
        self.bridge = WebChannelBridge(web_view)
        bridge_log("Bridge manager created bridge", "INIT")
        return self.bridge
    
    def destroy_bridge(self):
        """Clean up bridge resources"""
        if self.bridge:
            bridge_log("Bridge manager destroying bridge", "CLEANUP")
            self.bridge = None
            self.web_view = None
    
    def get_bridge(self):
        """Get current bridge instance"""
        return self.bridge
