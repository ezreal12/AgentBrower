#!/usr/bin/env python3
"""
AgentBrowser - Communication Bridge
QWebChannel bridge for Python ↔ JavaScript bidirectional communication.
"""

from PySide6.QtCore import QObject, Signal, Slot, Property, QJsonValue
from PySide6.QtWebChannel import QWebChannel
import json
import logging

logger = logging.getLogger(__name__)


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
            logger.info(f"Received from JS: {message_type}")
            
            if message_type == "connection_test":
                self._connected = True
                self.send_to_javascript.emit("connection_confirmed", {
                    "status": "connected",
                    "timestamp": str(self._get_timestamp())
                })
            
            elif message_type == "ml_request":
                # Parse ML request data
                request_data = json.loads(data) if isinstance(data, str) else data
                self.ml_request_received.emit(
                    request_data.get("task_type", "unknown"),
                    request_data
                )
            
            elif message_type == "browser_command":
                # Parse browser command data
                command_data = json.loads(data) if isinstance(data, str) else data
                self.browser_command_received.emit(
                    command_data.get("command", "unknown"),
                    command_data
                )
            
            else:
                # Generic message handling
                self.message_received.emit(message_type, data)
                
        except Exception as e:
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
        self.setup_channel()
    
    def setup_channel(self):
        """Setup QWebChannel and register Python bridge"""
        try:
            # Register Python bridge object
            self.channel.registerObject("pythonBridge", self.python_bridge)
            
            # Set the web channel on the web page
            self.web_view.page().setWebChannel(self.channel)
            
            logger.info("WebChannel bridge setup complete")
            
        except Exception as e:
            logger.error(f"Error setting up WebChannel: {e}")
            raise
    
    def get_bridge(self):
        """Get the Python bridge object"""
        return self.python_bridge
    
    def inject_javascript_bridge(self):
        """Inject JavaScript bridge code into web page"""
        js_bridge_code = """
        // AgentBrowser JavaScript Bridge
        (function() {
            if (window.AgentBridge) {
                return; // Already initialized
            }
            
            window.AgentBridge = {
                connected: false,
                callbacks: {},
                
                init: function() {
                    console.log('AgentBridge initializing...');
                    
                    if (typeof qt !== 'undefined' && qt.webChannelTransport) {
                        new QWebChannel(qt.webChannelTransport, function(channel) {
                            window.pythonBridge = channel.objects.pythonBridge;
                            
                            // Test connection
                            window.pythonBridge.receive_message('connection_test', '{}');
                            
                            // Connect signals
                            window.pythonBridge.send_to_javascript.connect(function(type, data) {
                                AgentBridge.handlePythonMessage(type, data);
                            });
                            
                            window.pythonBridge.ml_result_ready.connect(function(request_id, result) {
                                AgentBridge.handleMLResult(request_id, result);
                            });
                            
                            window.pythonBridge.status_update.connect(function(type, message) {
                                AgentBridge.handleStatusUpdate(type, message);
                            });
                            
                            AgentBridge.connected = true;
                            console.log('AgentBridge connected successfully');
                        });
                    } else {
                        console.error('QWebChannel not available');
                    }
                },
                
                sendToPython: function(messageType, data) {
                    if (this.connected && window.pythonBridge) {
                        window.pythonBridge.receive_message(messageType, JSON.stringify(data));
                    } else {
                        console.error('AgentBridge not connected');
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
        
        # Inject the JavaScript code
        self.web_view.page().runJavaScript(js_bridge_code)
        logger.info("JavaScript bridge code injected")
