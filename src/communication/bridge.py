#!/usr/bin/env python3
"""
AgentBrowser - Communication Bridge
QWebChannel bridge for Python ↔ JavaScript bidirectional communication.
"""

from PySide6.QtCore import QObject, Signal, Slot, Property, QJsonValue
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
    """Bridge object exposed to JavaScript via QWebChannel"""
    
    # Signals for JavaScript → Python communication
    message_received = Signal(str, str)  # (message_type, data)
    ml_request_received = Signal(str, dict)  # (task_type, parameters)
    browser_command_received = Signal(str, dict)  # (command, parameters)
    
    # Signals for Python → JavaScript communication
    send_to_javascript = Signal(str, dict)  # (message_type, data)
    ml_result_ready = Signal(str, dict)  # (request_id, result)
    status_update = Signal(str, str)  # (status_type, message)
    
    def __init__(self):
        super().__init__()
        self._setup_logging()
        self._connected = False
        self._message_counter = 0
        bridge_log("PythonBridge initialized", "INIT")
    
    def _setup_logging(self):
        """Setup logging for bridge operations"""
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            logger.addHandler(handler)
    
    @Property(bool, notify=send_to_javascript)
    def connected(self):
        """Property to check if bridge is connected"""
        return self._connected
    
    @Slot(str, str)
    def receive_message(self, message_type, data):
        """Receive message from JavaScript"""
        try:
            self._message_counter += 1
            bridge_log(f"Message #{self._message_counter} received from JS: {message_type}", "RECEIVE")
            bridge_log(f"Data: {data}", "DEBUG")
            
            if message_type == "connection_test":
                self._connected = True
                bridge_log("Connection test successful - bridge connected", "SUCCESS")
                self.send_to_javascript.emit("connection_confirmed", {
                    "status": "connected",
                    "timestamp": str(self._get_timestamp())
                })
            
            elif message_type == "ml_request":
                bridge_log("Processing ML request", "ACTION")
                # Parse ML request data
                request_data = json.loads(data) if isinstance(data, str) else data
                bridge_log(f"ML request data: {request_data}", "DEBUG")
                self.ml_request_received.emit(
                    request_data.get("task_type", "unknown"),
                    request_data
                )
            
            elif message_type == "browser_command":
                bridge_log("Processing browser command", "ACTION")
                # Parse browser command data
                command_data = json.loads(data) if isinstance(data, str) else data
                bridge_log(f"Browser command data: {command_data}", "DEBUG")
                self.browser_command_received.emit(
                    command_data.get("command", "unknown"),
                    command_data
                )
            
            else:
                # Generic message handling
                bridge_log(f"Generic message handling: {message_type}", "INFO")
                self.message_received.emit(message_type, data)
                
        except Exception as e:
            bridge_log(f"Error processing message from JS: {e}", "ERROR")
            logger.error(f"Error processing message from JS: {e}")
            self.send_error_to_javascript("message_processing_error", str(e))
    
    @Slot(str, dict)
    def send_ml_result(self, request_id, result):
        """Send ML processing result to JavaScript"""
        try:
            logger.info(f"Sending ML result to JS: {request_id}")
            self.ml_result_ready.emit(request_id, result)
        except Exception as e:
            logger.error(f"Error sending ML result: {e}")
    
    @Slot(str, str)
    def send_status(self, status_type, message):
        """Send status update to JavaScript"""
        try:
            self.status_update.emit(status_type, message)
        except Exception as e:
            logger.error(f"Error sending status update: {e}")
    
    @Slot(str, str)
    def send_error_to_javascript(self, error_type, error_message):
        """Send error message to JavaScript"""
        try:
            self.send_to_javascript.emit("error", {
                "type": error_type,
                "message": error_message,
                "timestamp": str(self._get_timestamp())
            })
        except Exception as e:
            logger.error(f"Error sending error to JS: {e}")
    
    @Slot(str, result=str)
    def echo_message(self, message):
        """Echo message back to JavaScript for testing"""
        return f"Echo: {message}"
    
    @Slot(result=str)
    def get_python_version(self):
        """Get Python version for JavaScript"""
        import sys
        return f"Python {sys.version}"
    
    @Slot(result=dict)
    def get_bridge_info(self):
        """Get bridge information for JavaScript"""
        return {
            "connected": self._connected,
            "message_counter": self._message_counter,
            "python_version": self.get_python_version()
        }
    
    def _get_timestamp(self):
        """Get current timestamp"""
        from datetime import datetime
        return datetime.now().isoformat()
    
    def increment_message_counter(self):
        """Increment message counter"""
        self._message_counter += 1


class WebChannelBridge:
    """Main bridge manager for QWebChannel communication"""
    
    def __init__(self, web_view):
        self.web_view = web_view
        self.channel = QWebChannel()
        self.python_bridge = PythonBridge()
        bridge_log("WebChannelBridge initializing", "INIT")
        self.setup_channel()
    
    def setup_channel(self):
        """Setup QWebChannel and register Python bridge"""
        try:
            bridge_log("Setting up QWebChannel", "ACTION")
            
            # First set the web channel on the web page
            bridge_log("Setting web channel on web page", "ACTION")
            self.web_view.page().setWebChannel(self.channel)
            bridge_log("Web channel set on page successfully", "SUCCESS")
            
            # Register Python bridge object AFTER setting the channel
            bridge_log("Registering Python bridge object as 'pythonBridge'", "ACTION")
            self.channel.registerObject("pythonBridge", self.python_bridge)
            bridge_log("Python bridge object registered successfully", "SUCCESS")
            
            # Verify registration
            registered_objects = self.channel.registeredObjects()
            bridge_log(f"Registered objects: {list(registered_objects.keys())}", "DEBUG")
            
            # Connect Python bridge signals to verify functionality
            self.python_bridge.send_to_javascript.connect(self._on_python_message)
            bridge_log("Python bridge signals connected", "SUCCESS")
            
            logger.info("WebChannel bridge setup complete")
            bridge_log("WebChannel bridge setup complete", "SUCCESS")
            
        except Exception as e:
            bridge_log(f"Error setting up WebChannel: {e}", "ERROR")
            logger.error(f"Error setting up WebChannel: {e}")
            raise
    
    def _on_python_message(self, message_type, data):
        """Handle messages from Python to JavaScript"""
        bridge_log(f"Sending message to JavaScript: {message_type}", "SEND")
    
    def get_bridge(self):
        """Get the Python bridge object"""
        return self.python_bridge
    
    def inject_javascript_bridge(self):
        """Inject JavaScript bridge code into web page"""
        # First inject qwebchannel.js if not available
        qwebchannel_js = """
        // Load QWebChannel if not available
        if (typeof QWebChannel === 'undefined') {
            // QWebChannel implementation for Qt WebEngine
            window.QWebChannel = function(transport, initCallback) {
                if (typeof transport !== "object" || typeof initCallback !== "function") {
                    console.error("Invalid arguments to QWebChannel constructor");
                    return;
                }
                
                var channel = this;
                this.transport = transport;
                this.objects = {};
                
                // Setup transport
                transport.onmessage = function(message) {
                    var data = JSON.parse(message.data);
                    if (data.type === "signal") {
                        channel.handleSignal(data);
                    } else if (data.type === "response") {
                        channel.handleResponse(data);
                    }
                };
                
                // Request object list
                this.exec({
                    "type": "init"
                });
                
                // Initialize callback
                if (initCallback) {
                    setTimeout(function() {
                        initCallback(channel);
                    }, 0);
                }
            };
            
            QWebChannel.prototype.exec = function(data) {
                this.transport.send(JSON.stringify(data));
            };
            
            QWebChannel.prototype.handleSignal = function(data) {
                // Handle signals from Python
            };
            
            QWebChannel.prototype.handleResponse = function(data) {
                // Handle responses from Python
            };
        }
        """
        
        js_bridge_code = """
        // AgentBrowser JavaScript Bridge
        (function() {
            if (window.AgentBridge) {
                return; // Already initialized
            }
            
            console.log('AgentBridge initializing...');
            
            window.AgentBridge = {
                connected: false,
                callbacks: {},
                
                init: function() {
                    console.log('AgentBridge init called');
                    
                    // Check if qt and webChannelTransport are available
                    if (typeof qt !== 'undefined' && qt.webChannelTransport) {
                        console.log('QWebChannel transport available');
                        
                        try {
                            new QWebChannel(qt.webChannelTransport, function(channel) {
                                console.log('QWebChannel created successfully');
                                window.pythonBridge = channel.objects.pythonBridge;
                                
                                if (window.pythonBridge) {
                                    console.log('Python bridge object found');
                                    
                                    // Test connection
                                    window.pythonBridge.receive_message('connection_test', '{}');
                                    
                                    // Connect signals
                                    window.pythonBridge.send_to_javascript.connect(function(type, data) {
                                        AgentBridge.handlePythonMessage(type, data);
                                    });
                                    
                                    window.pythonBridge.ml_result_ready.connect(function(request_id, result) {
                                        AgentBridge.handleMLResult(request_id, result);
                                    });
                    } else {
                        console.log('Waiting for QWebChannel... (attempt at ' + new Date().toLocaleTimeString() + ')');
                        setTimeout(check, 500);  // Increased interval for better debugging
                    }
                        }
                    } else {
                        console.error('AgentBridge not connected. Connected:', this.connected, 'Bridge:', !!window.pythonBridge);
                    }
                },
                
                handlePythonMessage: function(type, data) {
                    console.log('Received from Python:', type, data);
                    
                    if (this.callbacks[type]) {
                        this.callbacks[type](data);
                    }
                },
                
                handleMLResult: function(request_id, result) {
                    console.log('ML Result:', request_id, result);
                    
                    if (this.callbacks['ml_result_' + request_id]) {
                        this.callbacks['ml_result_' + request_id](result);
                    }
                },
                
                handleStatusUpdate: function(type, message) {
                    console.log('Status Update:', type, message);
                    
                    if (this.callbacks['status_' + type]) {
                        this.callbacks['status_' + type](message);
                    }
                },
                
                onMessage: function(type, callback) {
                    this.callbacks[type] = callback;
                },
                
                // Convenience methods
                requestML: function(taskType, parameters, callback) {
                    const requestId = 'ml_' + Date.now();
                    this.callbacks['ml_result_' + requestId] = callback;
                    
                    this.sendToPython('ml_request', {
                        request_id: requestId,
                        task_type: taskType,
                        parameters: parameters
                    });
                },
                
                sendBrowserCommand: function(command, parameters) {
                    this.sendToPython('browser_command', {
                        command: command,
                        parameters: parameters
                    });
                }
            };
            
            // Initialize when DOM is ready
            if (document.readyState === 'loading') {
                document.addEventListener('DOMContentLoaded', function() {
                    AgentBridge.init();
                });
            } else {
                AgentBridge.init();
            }
        })();
        """
        
        # Inject the JavaScript code with proper QWebChannel loading
        combined_js = qwebchannel_js + "\n" + js_bridge_code
        
        bridge_log("Injecting JavaScript bridge code", "ACTION")
        self.web_view.page().runJavaScript(combined_js, lambda result: 
            bridge_log(f"JavaScript injection result: {result}", "DEBUG"))
        
        # Also try to load the actual qwebchannel.js from Qt resources
        qwebchannel_loader = """
        (function() {
            // Try to load qwebchannel.js from Qt resources
            if (typeof qt !== 'undefined' && typeof QWebChannel === 'undefined') {
                console.log('Loading qwebchannel.js from Qt resources...');
                var script = document.createElement('script');
                script.src = 'qrc:///qtwebchannel/qwebchannel.js';
                script.onload = function() {
                    console.log('qwebchannel.js loaded successfully');
                    if (window.AgentBridge) {
                        window.AgentBridge.init();
                    }
                };
                script.onerror = function() {
                    console.log('Failed to load qwebchannel.js from Qt resources, using fallback');
                };
                document.head.appendChild(script);
            }
        })();
        """
        
        self.web_view.page().runJavaScript(qwebchannel_loader)
        logger.info("JavaScript bridge code injected")
