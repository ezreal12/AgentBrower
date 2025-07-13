#!/usr/bin/env python3
"""
AgentBrowser - Fixed Communication Bridge
Simplified and robust QWebChannel bridge implementation.
"""

from PySide6.QtCore import QObject, Signal, Slot, Property, QJsonValue, QTimer
from PySide6.QtWebChannel import QWebChannel
import json
import logging
import datetime

logger = logging.getLogger(__name__)


def bridge_log(message, log_type="INFO"):
    """Enhanced bridge logging with timestamp and type"""
    timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"🔗 [{timestamp}] BRIDGE-{log_type}: {message}")


class PythonBridge(QObject):
    """Simplified Python bridge object for QWebChannel"""
    
    # Signals for communication
    message_received = Signal(str, str)  # (message_type, data)
    ml_request_received = Signal(str, dict)  # (task_type, parameters)
    browser_command_received = Signal(str, dict)  # (command, parameters)
    
    def __init__(self):
        super().__init__()
        self._connected = False
        self._message_counter = 0
        bridge_log("PythonBridge initialized", "INIT")
    
    @Property(bool)
    def connected(self):
        """Check if bridge is connected"""
        return self._connected
    
    @Slot(str, str)
    def receive_message(self, message_type, data):
        """Receive message from JavaScript"""
        try:
            self._message_counter += 1
            bridge_log(f"Message #{self._message_counter} from JS: {message_type}", "RECEIVE")
            
            if message_type == "connection_test":
                self._connected = True
                bridge_log("Connection test successful!", "SUCCESS")
                return "Connection successful"
            
            elif message_type == "ml_request":
                request_data = json.loads(data) if isinstance(data, str) else data
                bridge_log(f"ML request: {request_data}", "ACTION")
                self.ml_request_received.emit(
                    request_data.get("task_type", "unknown"),
                    request_data
                )
                return "ML request received"
            
            elif message_type == "browser_command":
                command_data = json.loads(data) if isinstance(data, str) else data
                bridge_log(f"Browser command: {command_data}", "ACTION")
                self.browser_command_received.emit(
                    command_data.get("command", "unknown"),
                    command_data
                )
                return "Browser command received"
            
            else:
                self.message_received.emit(message_type, data)
                return "Message received"
                
        except Exception as e:
            bridge_log(f"Error processing message: {e}", "ERROR")
            return f"Error: {e}"
    
    @Slot(str)
    def echo_test(self, message):
        """Simple echo test for debugging"""
        bridge_log(f"Echo test: {message}", "TEST")
        return f"Echo: {message}"
    
    @Slot()
    def get_status(self):
        """Get bridge status"""
        status = {
            "connected": self._connected,
            "message_count": self._message_counter,
            "timestamp": datetime.datetime.now().isoformat()
        }
        bridge_log(f"Status requested: {status}", "STATUS")
        return json.dumps(status)


class WebChannelBridge:
    """Simplified WebChannel bridge manager"""
    
    def __init__(self, web_view):
        self.web_view = web_view
        self.channel = QWebChannel()
        self.python_bridge = PythonBridge()
        
        bridge_log("WebChannelBridge created", "INIT")
        self.setup_channel()
    
    def setup_channel(self):
        """Setup QWebChannel and register bridge"""
        try:
            bridge_log("Setting up QWebChannel", "ACTION")
            
            # Set web channel first
            self.web_view.page().setWebChannel(self.channel)
            bridge_log("Web channel set on page", "SUCCESS")
            
            # Register Python bridge
            self.channel.registerObject("pythonBridge", self.python_bridge)
            bridge_log("Python bridge registered as 'pythonBridge'", "SUCCESS")
            
            # Verify registration
            objects = self.channel.registeredObjects()
            bridge_log(f"Registered objects: {list(objects.keys())}", "DEBUG")
            
            # Setup delayed injection
            QTimer.singleShot(1000, self.inject_javascript_bridge)
            
        except Exception as e:
            bridge_log(f"Error setting up channel: {e}", "ERROR")
            raise
    
    def get_bridge(self):
        """Get the Python bridge object"""
        return self.python_bridge
    
    def inject_javascript_bridge(self):
        """Inject simplified JavaScript bridge code"""
        bridge_log("Injecting JavaScript bridge code", "ACTION")
        
        js_code = """
        // AgentBrowser - Simplified JavaScript Bridge
        (function() {
            console.log('🔗 AgentBridge: Starting initialization...');
            
            // Global AgentBridge object
            window.AgentBridge = {
                connected: false,
                pythonBridge: null,
                retryCount: 0,
                maxRetries: 10,
                
                init: function() {
                    this.retryCount++;
                    console.log('🔗 AgentBridge: Init attempt #' + this.retryCount);
                    
                    if (this.retryCount > this.maxRetries) {
                        console.error('🔗 AgentBridge: Max retries exceeded');
                        return;
                    }
                    
                    // Check for QWebChannel
                    if (typeof QWebChannel === 'undefined') {
                        console.log('🔗 AgentBridge: QWebChannel not available, retrying...');
                        setTimeout(() => this.init(), 500);
                        return;
                    }
                    
                    // Check for qt.webChannelTransport
                    if (typeof qt === 'undefined' || !qt.webChannelTransport) {
                        console.log('🔗 AgentBridge: qt.webChannelTransport not available, retrying...');
                        setTimeout(() => this.init(), 500);
                        return;
                    }
                    
                    try {
                        // Create QWebChannel
                        new QWebChannel(qt.webChannelTransport, (channel) => {
                            console.log('🔗 AgentBridge: QWebChannel created');
                            console.log('🔗 AgentBridge: Available objects:', Object.keys(channel.objects));
                            
                            // Get Python bridge
                            this.pythonBridge = channel.objects.pythonBridge;
                            
                            if (this.pythonBridge) {
                                console.log('🔗 AgentBridge: Python bridge found!');
                                this.connected = true;
                                this.testConnection();
                            } else {
                                console.error('🔗 AgentBridge: Python bridge not found');
                                setTimeout(() => this.init(), 1000);
                            }
                        });
                    } catch (error) {
                        console.error('🔗 AgentBridge: Error creating QWebChannel:', error);
                        setTimeout(() => this.init(), 1000);
                    }
                },
                
                testConnection: function() {
                    if (!this.pythonBridge) {
                        console.error('🔗 AgentBridge: Cannot test - no Python bridge');
                        return;
                    }
                    
                    console.log('🔗 AgentBridge: Testing connection...');
                    
                    try {
                        // Test echo first
                        const echoResult = this.pythonBridge.echo_test('Hello from JavaScript!');
                        console.log('🔗 AgentBridge: Echo test result:', echoResult);
                        
                        // Test connection
                        const testResult = this.pythonBridge.receive_message('connection_test', JSON.stringify({
                            timestamp: new Date().toISOString(),
                            test: 'connection'
                        }));
                        console.log('🔗 AgentBridge: Connection test result:', testResult);
                        
                        // Get status
                        const status = this.pythonBridge.get_status();
                        console.log('🔗 AgentBridge: Bridge status:', status);
                        
                        console.log('🔗 AgentBridge: ✅ Connection successful!');
                        
                    } catch (error) {
                        console.error('🔗 AgentBridge: ❌ Connection test failed:', error);
                        this.connected = false;
                    }
                },
                
                sendMessage: function(type, data) {
                    if (!this.connected || !this.pythonBridge) {
                        console.error('🔗 AgentBridge: Not connected');
                        return false;
                    }
                    
                    try {
                        const result = this.pythonBridge.receive_message(type, JSON.stringify(data));
                        console.log('🔗 AgentBridge: Message sent:', type, 'Result:', result);
                        return true;
                    } catch (error) {
                        console.error('🔗 AgentBridge: Send error:', error);
                        return false;
                    }
                },
                
                // Convenience methods
                requestML: function(taskType, parameters) {
                    return this.sendMessage('ml_request', {
                        task_type: taskType,
                        parameters: parameters,
                        request_id: 'ml_' + Date.now()
                    });
                },
                
                sendBrowserCommand: function(command, parameters) {
                    return this.sendMessage('browser_command', {
                        command: command,
                        parameters: parameters
                    });
                }
            };
            
            // Auto-initialize
            console.log('🔗 AgentBridge: Starting auto-initialization...');
            window.AgentBridge.init();
            
            // Also try initialization on DOMContentLoaded
            if (document.readyState === 'loading') {
                document.addEventListener('DOMContentLoaded', () => {
                    console.log('🔗 AgentBridge: DOM loaded, re-initializing...');
                    setTimeout(() => window.AgentBridge.init(), 100);
                });
            }
        })();
        """
        
        # Inject the code
        self.web_view.page().runJavaScript(js_code, self._on_js_injection_complete)
    
    def _on_js_injection_complete(self, result):
        """Handle JavaScript injection completion"""
        bridge_log(f"JavaScript injection complete: {result}", "SUCCESS")
