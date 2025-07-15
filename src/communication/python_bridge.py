#!/usr/bin/env python3
"""
AgentBrowser - Python Bridge Module
Simplified Python bridge object for QWebChannel communication.
"""

from PySide6.QtCore import QObject, Signal, Slot, Property
import json
import datetime
import sys
import os

# Add ml module to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'ml'))
from smollm3_service import get_smollm3_service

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
        self._web_view = None  # Will be set by WebChannelBridge
        bridge_log("PythonBridge initialized", "INIT")
    
    def set_web_view(self, web_view):
        """Set web view for JavaScript communication"""
        self._web_view = web_view
        bridge_log("Web view set for JavaScript communication", "INIT")
    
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
            
            # HuggingFace message handling
            elif message_type in ["hf_status_request", "hf_load_model", "hf_unload_model", 
                                "hf_inference", "hf_question_answering", "smollm3_test", "smollm3_unload"]:
                request_data = json.loads(data) if isinstance(data, str) else data
                bridge_log(f"HuggingFace request: {message_type} - {request_data}", "ACTION")
                self.ml_request_received.emit(message_type, request_data)
                return f"HuggingFace {message_type} request received"
            
            else:
                bridge_log(f"Unknown message type: {message_type}", "WARNING")
                return f"Unknown message type: {message_type}"
                
        except Exception as e:
            bridge_log(f"Error processing message: {e}", "ERROR")
            return f"Error: {e}"
    
    @Slot(str)
    def echo_test(self, message):
        """Echo test for debugging"""
        bridge_log(f"Echo test received: {message}", "TEST")
        return f"Echo: {message}"
    
    @Slot(str)
    def test_connection(self, message):
        """Test connection from JavaScript"""
        bridge_log(f"Test connection received: {message}", "TEST")
        self._connected = True
        return "Connection test successful"
    
    def send_to_javascript(self, message_type, data):
        """Send message to JavaScript"""
        if not self._web_view:
            bridge_log("Cannot send to JavaScript: web_view not set", "ERROR")
            return
        
        try:
            # Convert data to JSON string
            data_json = json.dumps(data) if not isinstance(data, str) else data
            
            # Create JavaScript code to trigger callback
            js_code = f"""
            console.log('🔗 === Message from Python ===');
            console.log('🔗 Type: {message_type}');
            console.log('🔗 Data: {data_json}');
            
            if (window.AgentBridge && window.AgentBridge.triggerCallback) {{
                try {{
                    var parsedData = {data_json};
                    window.AgentBridge.triggerCallback('{message_type}', parsedData);
                    console.log('🔗 ✅ Callback triggered successfully');
                }} catch (error) {{
                    console.error('🔗 ❌ Error triggering callback:', error);
                }}
            }} else {{
                console.error('🔗 ❌ AgentBridge or triggerCallback not available');
            }}
            """
            
            # Execute JavaScript
            self._web_view.page().runJavaScript(js_code)
            bridge_log(f"Message sent to JavaScript: {message_type}", "SEND")
            
        except Exception as e:
            bridge_log(f"Error sending message to JavaScript: {e}", "ERROR")
    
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


class MLRequestHandler:
    """Handle ML requests from the bridge"""
    
    def __init__(self, python_bridge):
        self.python_bridge = python_bridge
        
    def handle_ml_request(self, task_type, parameters):
        """Handle ML request with SmolLM3-3B service integration"""
        bridge_log(f"🤖 ML Request: {task_type}, Params: {parameters}", "ML")
        
        try:
            smollm3 = get_smollm3_service()
            
            if task_type == "hf_status_request":
                # Get real SmolLM3 status
                status = smollm3.get_status()
                response_data = {
                    "huggingface_available": True,
                    "torch_available": True,
                    "smollm3_status": status,
                    "loaded_models": {"SmolLM3-3B": status["is_loaded"]},
                    "memory_usage": {"used_percent": 45}
                }
                self.python_bridge.send_to_javascript("hf_status_response", response_data)
                
            elif task_type == "hf_load_model":
                model_key = parameters.get("model_key", "unknown")
                if model_key == "smollm3":
                    result = smollm3.load_model()
                    if result["success"]:
                        response_data = {
                            "success": True,
                            "message": "SmolLM3-3B model loaded successfully",
                            "load_time": result.get("load_time", 0),
                            "model_params": result.get("model_params", 0)
                        }
                        self.python_bridge.send_to_javascript("hf_model_loaded", response_data)
                    else:
                        response_data = {
                            "success": False,
                            "error": result.get("error", "Unknown error")
                        }
                        self.python_bridge.send_to_javascript("hf_model_error", response_data)
                        
            elif task_type == "hf_inference":
                request_id = parameters.get("request_id", "unknown")
                text = parameters.get("text", "")
                result = smollm3.generate_text(text)
                
                if result["success"]:
                    response_data = {
                        "success": True,
                        "generated_text": result["generated_text"],
                        "input_text": text,
                        "processing_time": result["processing_time"],
                        "input_tokens": result.get("input_tokens", 0),
                        "output_tokens": result.get("output_tokens", 0)
                    }
                    self.python_bridge.send_to_javascript(f"hf_result_{request_id}", response_data)
                else:
                    response_data = {
                        "success": False,
                        "error": result.get("error", "Unknown error")
                    }
                    self.python_bridge.send_to_javascript(f"hf_result_{request_id}", response_data)
                    
            elif task_type == "smollm3_test":
                result = smollm3.test_model()
                response_data = {
                    "success": result["success"],
                    "generated_text": result.get("generated_text", ""),
                    "processing_time": result.get("processing_time", 0),
                    "error": result.get("error", None)
                }
                self.python_bridge.send_to_javascript("smollm3_test_result", response_data)
                
            elif task_type == "smollm3_unload":
                result = smollm3.unload_model()
                response_data = {
                    "success": result["success"],
                    "error": result.get("error", None)
                }
                self.python_bridge.send_to_javascript("smollm3_unload_result", response_data)
                
        except Exception as e:
            bridge_log(f"❌ Error handling ML request: {e}", "ERROR")
            error_response = {
                "success": False,
                "error": str(e)
            }
            self.python_bridge.send_to_javascript("ml_error", error_response)
