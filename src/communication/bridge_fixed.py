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
import sys
import os

# Add ml module to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'ml'))
from smollm3_service import get_smollm3_service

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
            
            # 🔥 FIX: Add HuggingFace message handling
            elif message_type == "hf_status_request":
                request_data = json.loads(data) if isinstance(data, str) else data
                bridge_log(f"HuggingFace status request: {request_data}", "ACTION")
                self.ml_request_received.emit("hf_status_request", request_data)
                return "HuggingFace status request received"
            
            elif message_type == "hf_load_model":
                request_data = json.loads(data) if isinstance(data, str) else data
                bridge_log(f"HuggingFace load model request: {request_data}", "ACTION")
                self.ml_request_received.emit("hf_load_model", request_data)
                return "HuggingFace load model request received"
            
            elif message_type == "hf_unload_model":
                request_data = json.loads(data) if isinstance(data, str) else data
                bridge_log(f"HuggingFace unload model request: {request_data}", "ACTION")
                self.ml_request_received.emit("hf_unload_model", request_data)
                return "HuggingFace unload model request received"
            
            elif message_type == "hf_inference":
                request_data = json.loads(data) if isinstance(data, str) else data
                bridge_log(f"HuggingFace inference request: {request_data}", "ACTION")
                self.ml_request_received.emit("hf_inference", request_data)
                return "HuggingFace inference request received"
            
            elif message_type == "hf_question_answering":
                request_data = json.loads(data) if isinstance(data, str) else data
                bridge_log(f"HuggingFace Q&A request: {request_data}", "ACTION")
                self.ml_request_received.emit("hf_question_answering", request_data)
                return "HuggingFace Q&A request received"
            
            else:
                self.message_received.emit(message_type, data)
                return "Message received"
                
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


class WebChannelBridge(QObject):
    """Enhanced WebChannel bridge with comprehensive logging and error handling"""
    
    # QWebChannel JavaScript code (inline to avoid resource loading issues)
    QWEBCHANNEL_JS = '''
/****************************************************************************
**
** Copyright (C) 2016 The Qt Company Ltd.
** Copyright (C) 2016 Klarälvdalens Datakonsult AB, a KDAB Group company
**
****************************************************************************/

"use strict";

(function() {

var QWebChannelMessageTypes = {
    signal: 1,
    propertyUpdate: 2,
    init: 3,
    idle: 4,
    debug: 5,
    invokeMethod: 6,
    connectToSignal: 7,
    disconnectFromSignal: 8,
    setProperty: 9,
    response: 10,
};

var QWebChannel = function(transport, initCallback)
{
    if (typeof transport !== "object" || typeof transport.send !== "function") {
        console.error("The QWebChannel expects a transport object with a send function and onmessage callback property." +
                     " Given is: transport: " + typeof(transport) + ", transport.send: " + typeof(transport.send));
        return;
    }

    var channel = this;
    this.transport = transport;

    this.send = function(data)
    {
        if (typeof(data) !== "string") {
            data = JSON.stringify(data);
        }
        channel.transport.send(data);
    };

    this.transport.onmessage = function(message)
    {
        var data = message.data;
        if (typeof data === "string") {
            data = JSON.parse(data);
        }
        switch (data.type) {
            case QWebChannelMessageTypes.signal:
                channel.handleSignal(data);
                break;
            case QWebChannelMessageTypes.response:
                channel.handleResponse(data);
                break;
            case QWebChannelMessageTypes.propertyUpdate:
                channel.handlePropertyUpdate(data);
                break;
            default:
                console.error("invalid message received:", message.data);
                break;
        }
    };

    this.execCallbacks = {};
    this.execId = 0;
    this.exec = function(data, callback)
    {
        if (!callback) {
            // if no callback is given, send directly
            channel.send(data);
            return;
        }
        if (channel.execId === Number.MAX_VALUE) {
            // wrap
            channel.execId = Number.MIN_VALUE;
        }
        if (data.hasOwnProperty("id")) {
            console.error("Cannot exec message with property id: " + JSON.stringify(data));
            return;
        }
        data.id = channel.execId++;
        channel.execCallbacks[data.id] = callback;
        channel.send(data);
    };

    this.objects = {};

    this.handleSignal = function(message)
    {
        var object = channel.objects[message.object];
        if (object) {
            object.signalEmitted(message.signal, message.args);
        } else {
            console.warn("Unhandled signal: " + message.object + "::" + message.signal);
        }
    };

    this.handleResponse = function(message)
    {
        if (!message.hasOwnProperty("id")) {
            console.error("Invalid response message received: ", JSON.stringify(message));
            return;
        }
        channel.execCallbacks[message.id](message.data);
        delete channel.execCallbacks[message.id];
    };

    this.handlePropertyUpdate = function(message)
    {
        for (var i in message.data) {
            var data = message.data[i];
            var object = channel.objects[data.object];
            if (object) {
                object.propertyUpdate(data.signals, data.properties);
            } else {
                console.warn("Unhandled property update: " + data.object + " :: " + JSON.stringify(data));
            }
        }
        channel.exec({type: QWebChannelMessageTypes.idle});
    };

    this.debug = function(message)
    {
        channel.send({type: QWebChannelMessageTypes.debug, data: message});
    };

    channel.exec({type: QWebChannelMessageTypes.init}, function(data) {
        for (var objectName in data) {
            var object = new QObject(objectName, data[objectName], channel);
        }
        // now unwrap properties, which might reference other registered objects
        for (var objectName in channel.objects) {
            channel.objects[objectName].unwrapProperties();
        }
        if (initCallback) {
            initCallback(channel);
        }
        channel.exec({type: QWebChannelMessageTypes.idle});
    });
};

function QObject(name, data, webChannel)
{
    this.__id__ = name;
    webChannel.objects[name] = this;

    // List of callbacks that get invoked upon signal emission
    this.__objectSignals__ = {};

    // Cache of all properties, updated when a notify signal is emitted
    this.__propertyCache__ = {};

    var object = this;

    // ----------------------------------------------------------------------

    this.unwrapQObject = function(response)
    {
        if (response instanceof Array) {
            // support list of objects
            var ret = new Array(response.length);
            for (var i = 0; i < response.length; ++i) {
                ret[i] = object.unwrapQObject(response[i]);
            }
            return ret;
        }
        if (!response
            || !response["__QObject*__"]
            || response.id === undefined) {
            return response;
        }

        var objectId = response.id;
        if (webChannel.objects[objectId])
            return webChannel.objects[objectId];

        if (!response.data) {
            console.error("Cannot unwrap unknown QObject " + objectId + " without data.");
            return;
        }

        var qObject = new QObject( objectId, response.data, webChannel );
        qObject.destroyed.connect(function() {
            if (webChannel.objects[objectId] === qObject) {
                delete webChannel.objects[objectId];
                // reset the now deleted QObject to an empty {} object
                // just assigning {} though would not have the desired effect, but the
                // below also ensures all external references will see the empty map
                // NOTE: this detour is necessary to workaround QTBUG-40021
                var propertyNames = [];
                for (var propertyName in qObject) {
                    propertyNames.push(propertyName);
                }
                for (var idx in propertyNames) {
                    delete qObject[propertyNames[idx]];
                }
            }
        });
        // here we are already initialized, and thus must directly unwrap the properties
        qObject.unwrapProperties();
        return qObject;
    };

    this.unwrapProperties = function()
    {
        for (var propertyIdx in object.__propertyCache__) {
            object.__propertyCache__[propertyIdx] = object.unwrapQObject(object.__propertyCache__[propertyIdx]);
        }
    };

    function addSignal(signalData, isPropertyNotifySignal)
    {
        var signalName = signalData[0];
        var signalIndex = signalData[1];
        object[signalName] = {
            connect: function(callback) {
                if (typeof(callback) !== "function") {
                    console.error("Bad callback given to connect to signal " + signalName);
                    return;
                }

                object.__objectSignals__[signalIndex] = object.__objectSignals__[signalIndex] || [];
                object.__objectSignals__[signalIndex].push(callback);

                if (!isPropertyNotifySignal && signalName !== "destroyed") {
                    // only required for "pure" signals, handled separately for properties in propertyUpdate
                    // also note that we always get notified about the destroyed signal
                    webChannel.exec({
                        type: QWebChannelMessageTypes.connectToSignal,
                        object: object.__id__,
                        signal: signalIndex
                    });
                }
            },
            disconnect: function(callback) {
                if (typeof(callback) !== "function") {
                    console.error("Bad callback given to disconnect from signal " + signalName);
                    return;
                }
                object.__objectSignals__[signalIndex] = object.__objectSignals__[signalIndex] || [];
                var idx = object.__objectSignals__[signalIndex].indexOf(callback);
                if (idx === -1) {
                    console.error("Cannot find connection of signal " + signalName + " to given function");
                    return;
                }
                object.__objectSignals__[signalIndex].splice(idx, 1);
                if (!isPropertyNotifySignal && object.__objectSignals__[signalIndex].length === 0) {
                    // only required for "pure" signals, handled separately for properties in propertyUpdate
                    webChannel.exec({
                        type: QWebChannelMessageTypes.disconnectFromSignal,
                        object: object.__id__,
                        signal: signalIndex
                    });
                }
            }
        };
    }

    /**
     * Invokes all callbacks for the given signalname. Also works for property notify callbacks.
     */
    function invokeSignalCallbacks(signalName, signalArgs)
    {
        var connections = object.__objectSignals__[signalName];
        if (connections) {
            connections.forEach(function(callback) {
                callback.apply(callback, signalArgs);
            });
        }
    }

    this.propertyUpdate = function(signals, propertyMap)
    {
        // update property cache
        for (var propertyIndex in propertyMap) {
            var propertyValue = propertyMap[propertyIndex];
            object.__propertyCache__[propertyIndex] = propertyValue;
        }

        for (var signalName in signals) {
            // Invoke all callbacks, as signalEmitted() does not. This ensures the
            // property cache is updated before the callbacks are invoked.
            invokeSignalCallbacks(signalName, signals[signalName]);
        }
    };

    this.signalEmitted = function(signalName, signalArgs)
    {
        invokeSignalCallbacks(signalName, signalArgs);
    };

    function addMethod(methodData)
    {
        var methodName = methodData[0];
        var methodIdx = methodData[1];
        object[methodName] = function() {
            var args = [];
            var callback;
            for (var i = 0; i < arguments.length; ++i) {
                if (typeof arguments[i] === "function")
                    callback = arguments[i];
                else
                    args.push(arguments[i]);
            }

            webChannel.exec({
                "type": QWebChannelMessageTypes.invokeMethod,
                "object": object.__id__,
                "method": methodIdx,
                "args": args
            }, function(response) {
                if (response !== undefined) {
                    var result = object.unwrapQObject(response);
                    if (callback) {
                        (callback)(result);
                    }
                }
            });
        };
    }

    function bindGetterSetter(propertyInfo)
    {
        var propertyIndex = propertyInfo[0];
        var propertyName = propertyInfo[1];
        var notifySignalData = propertyInfo[2];
        // initialize property cache with current value
        // NOTE: if this is an object, it is not directly unwrapped as it might
        // reference other QObject that we do not know yet
        object.__propertyCache__[propertyIndex] = propertyInfo[3];

        if (notifySignalData) {
            if (notifySignalData[0] === 1) {
                // signal name is optimized away, reconstruct the actual name
                notifySignalData[0] = propertyName + "Changed";
            }
            addSignal(notifySignalData, true);
        }

        Object.defineProperty(object, propertyName, {
            configurable: true,
            get: function () {
                var propertyValue = object.__propertyCache__[propertyIndex];
                if (propertyValue === undefined) {
                    // This shouldn't happen
                    console.warn("Undefined value in property cache for property \"" + propertyName + "\" in object " + object.__id__);
                }

                return propertyValue;
            },
            set: function(value) {
                if (value === undefined) {
                    console.warn("Property setter for " + propertyName + " called with undefined value!");
                    return;
                }
                object.__propertyCache__[propertyIndex] = value;
                webChannel.exec({
                    "type": QWebChannelMessageTypes.setProperty,
                    "object": object.__id__,
                    "property": propertyIndex,
                    "value": value
                });
            }
        });

    }

    // ----------------------------------------------------------------------

    data.methods.forEach(addMethod);

    data.properties.forEach(bindGetterSetter);

    data.signals.forEach(function(signal) { addSignal(signal, false); });

    for (var name in data.enums) {
        object[name] = data.enums[name];
    }
}

//required for use with nodejs
if (typeof module === 'object') {
    module.exports = {
        QWebChannel: QWebChannel
    };
}

if (typeof window !== "undefined") {
    window.QWebChannel = QWebChannel;
}

})();
'''
    
    def __init__(self, web_view):
        super().__init__()
        self.web_view = web_view
        self.python_bridge = PythonBridge()
        self.python_bridge.set_web_view(web_view)
        self.channel = None
        self.setup_channel()
    
    def setup_channel(self):
        """Setup QWebChannel and register bridge with detailed logging"""
        try:
            bridge_log("=== QWebChannel Setup Started ===", "ACTION")
            bridge_log(f"WebView object: {self.web_view}", "DEBUG")
            bridge_log(f"WebView page: {self.web_view.page()}", "DEBUG")
            bridge_log(f"QWebChannel object: {self.channel}", "DEBUG")
            bridge_log(f"PythonBridge object: {self.python_bridge}", "DEBUG")
            
            # Step 1: Set web channel first
            bridge_log("Step 1: Setting web channel on page", "ACTION")
            self.web_view.page().setWebChannel(self.channel)
            bridge_log("✅ Web channel set on page successfully", "SUCCESS")
            
            # Step 2: Set web view reference in Python bridge
            bridge_log("Step 2: Setting web view reference in Python bridge", "ACTION")
            self.python_bridge.set_web_view(self.web_view)
            bridge_log("✅ Web view reference set in Python bridge", "SUCCESS")
            
            # Step 3: Register Python bridge
            bridge_log("Step 3: Registering Python bridge object", "ACTION")
            self.channel.registerObject("pythonBridge", self.python_bridge)
            bridge_log("✅ Python bridge registered as 'pythonBridge'", "SUCCESS")
            
            # Step 4: Verify registration
            bridge_log("Step 4: Verifying object registration", "ACTION")
            objects = self.channel.registeredObjects()
            bridge_log(f"✅ Registered objects count: {len(objects)}", "DEBUG")
            bridge_log(f"✅ Registered object names: {list(objects.keys())}", "DEBUG")
            
            for name, obj in objects.items():
                bridge_log(f"  - Object '{name}': {obj} (type: {type(obj)})", "DEBUG")
            
            # Step 5: Connect signals for monitoring
            bridge_log("Step 5: Connecting bridge signals", "ACTION")
            self.python_bridge.message_received.connect(self._on_message_received)
            self.python_bridge.ml_request_received.connect(self._on_ml_request)
            self.python_bridge.browser_command_received.connect(self._on_browser_command)
            bridge_log("✅ Bridge signals connected", "SUCCESS")
            
            # Step 6: Setup delayed JavaScript injection
            bridge_log("Step 6: Scheduling JavaScript injection (1000ms delay)", "ACTION")
            QTimer.singleShot(1000, self.inject_javascript_bridge)
            
            bridge_log("=== QWebChannel Setup Completed Successfully ===", "SUCCESS")
            
        except Exception as e:
            bridge_log(f"❌ Error setting up channel: {e}", "ERROR")
            bridge_log(f"❌ Exception type: {type(e)}", "ERROR")
            import traceback
            bridge_log(f"❌ Traceback: {traceback.format_exc()}", "ERROR")
            raise
    
    def _on_message_received(self, message_type, data):
        """Handle message received signal with logging"""
        bridge_log(f"📨 Signal: message_received - Type: {message_type}, Data: {data}", "SIGNAL")
    
    def _on_ml_request(self, task_type, parameters):
        """Handle ML request signal with logging"""
        bridge_log(f"🤖 Signal: ml_request_received - Task: {task_type}, Params: {parameters}", "SIGNAL")
        
        # 🔥 FIX: Add SmolLM3-3B service integration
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
                
                if model_key == "smollm3" or "SmolLM3" in model_key:
                    # Load SmolLM3-3B model
                    bridge_log("Loading SmolLM3-3B model...", "ACTION")
                    result = smollm3.load_model()
                    
                    if result["success"]:
                        response_data = {
                            "model_key": model_key,
                            "status": "loaded",
                            "message": result["message"],
                            "load_time": result.get("load_time", 0),
                            "model_params": result.get("model_params", 0)
                        }
                        self.python_bridge.send_to_javascript("hf_model_loaded", response_data)
                    else:
                        response_data = {
                            "model_key": model_key,
                            "status": "error",
                            "error": result["error"]
                        }
                        self.python_bridge.send_to_javascript("hf_model_error", response_data)
                else:
                    # Mock response for other models
                    response_data = {
                        "model_key": model_key,
                        "status": "loaded",
                        "message": "Mock model loaded successfully"
                    }
                    self.python_bridge.send_to_javascript("hf_model_loaded", response_data)
                
            elif task_type == "hf_inference":
                request_id = parameters.get("request_id", "unknown")
                text = parameters.get("text", "")
                model_key = parameters.get("model_key", "unknown")
                
                if model_key == "smollm3" or "SmolLM3" in model_key:
                    # Use SmolLM3-3B for inference
                    bridge_log(f"SmolLM3 inference: {text[:50]}...", "ACTION")
                    result = smollm3.generate_text(text, max_new_tokens=200)
                    
                    if result["success"]:
                        response_data = {
                            "request_id": request_id,
                            "input_text": text,
                            "model_name": "SmolLM3-3B",
                            "result": result["generated_text"],
                            "processing_time": result["generation_time"],
                            "input_tokens": result.get("input_tokens", 0),
                            "output_tokens": result.get("output_tokens", 0)
                        }
                    else:
                        response_data = {
                            "request_id": request_id,
                            "error": result["error"],
                            "message": result["message"]
                        }
                    
                    self.python_bridge.send_to_javascript(f"hf_result_{request_id}", response_data)
                else:
                    # Mock response for other models
                    response_data = {
                        "request_id": request_id,
                        "input_text": text,
                        "model_name": model_key,
                        "result": [{"label": "POSITIVE", "score": 0.9998}],
                        "processing_time": 0.123
                    }
                    self.python_bridge.send_to_javascript(f"hf_result_{request_id}", response_data)
                
            elif task_type == "hf_question_answering":
                request_id = parameters.get("request_id", "unknown")
                question = parameters.get("question", "")
                context = parameters.get("context", "")
                
                # Use SmolLM3-3B for Q&A
                prompt = f"Context: {context}\n\nQuestion: {question}\n\nAnswer:"
                bridge_log(f"SmolLM3 Q&A: {question}", "ACTION")
                result = smollm3.generate_text(prompt, max_new_tokens=300)
                
                if result["success"]:
                    response_data = {
                        "request_id": request_id,
                        "question": question,
                        "answer": result["generated_text"],
                        "confidence": 0.95,
                        "processing_time": result["generation_time"]
                    }
                else:
                    response_data = {
                        "request_id": request_id,
                        "question": question,
                        "answer": "Sorry, I couldn't process your question.",
                        "error": result["error"],
                        "confidence": 0.0,
                        "processing_time": 0
                    }
                
                self.python_bridge.send_to_javascript(f"hf_result_{request_id}", response_data)
                
            # 🔥 NEW: Add SmolLM3 specific commands
            elif task_type == "smollm3_test":
                bridge_log("Testing SmolLM3-3B model...", "ACTION")
                result = smollm3.test_model()
                self.python_bridge.send_to_javascript("smollm3_test_result", result)
                
            elif task_type == "smollm3_unload":
                bridge_log("Unloading SmolLM3-3B model...", "ACTION")
                result = smollm3.unload_model()
                self.python_bridge.send_to_javascript("smollm3_unload_result", result)
                
        except Exception as e:
            bridge_log(f"Error handling ML request: {e}", "ERROR")
            import traceback
            bridge_log(f"Traceback: {traceback.format_exc()}", "ERROR")
    
    def _on_browser_command(self, command, parameters):
        """Handle browser command signal with logging"""
        bridge_log(f"🌐 Signal: browser_command_received - Command: {command}, Params: {parameters}", "SIGNAL")
    
    def get_bridge(self):
        """Get the Python bridge object"""
        bridge_log(f"Bridge object requested: {self.python_bridge}", "DEBUG")
        return self.python_bridge
    
    def inject_javascript_bridge(self):
        """Inject simplified JavaScript bridge code with comprehensive logging"""
        bridge_log("=== JavaScript Bridge Injection Started ===", "ACTION")
        
        # Check page state before injection
        page = self.web_view.page()
        bridge_log(f"Page object: {page}", "DEBUG")
        bridge_log(f"Page URL: {page.url().toString()}", "DEBUG")
        bridge_log(f"Page load progress: {self.web_view.loadProgress}", "DEBUG")
        
        # First inject QWebChannel JavaScript code
        qwebchannel_injection = f"""
        // Step 0: Load QWebChannel inline to avoid resource loading issues
        console.log('🔗 === Loading QWebChannel inline ===');
        {self.QWEBCHANNEL_JS}
        console.log('🔗 ✅ QWebChannel loaded inline successfully');
        """
        
        js_code = """
        // AgentBrowser - Enhanced JavaScript Bridge with Comprehensive Logging
        console.log('🔗 === JavaScript Bridge Initialization Started ===');
        console.log('🔗 Browser:', navigator.userAgent);
        console.log('🔗 Location:', window.location.href);
        console.log('🔗 Document ready state:', document.readyState);
        
        window.AgentBridge = {
            connected: false,
            pythonBridge: null,
            retryCount: 0,
            maxRetries: 15,
            channel: null,
            
            init: function() {
                console.log('🔗 === AgentBridge.init() called ===');
                console.log('🔗 Attempt:', this.retryCount + 1, '/', this.maxRetries);
                console.log('🔗 Current state - connected:', this.connected, 'pythonBridge:', !!this.pythonBridge);
                
                // Step 1: Check qt object availability
                console.log('🔗 Step 1: Checking qt object availability...');
                if (typeof qt === 'undefined') {
                    console.warn('🔗 ❌ qt object not available');
                    console.log('🔗 Available globals:', Object.keys(window).filter(k => k.startsWith('q') || k.includes('qt')));
                    this.retryCount++;
                    if (this.retryCount < this.maxRetries) {
                        console.log('🔗 ⏰ Retrying in 500ms...');
                        setTimeout(() => this.init(), 500);
                    } else {
                        console.error('🔗 ❌ FATAL: Failed to find qt object after', this.maxRetries, 'attempts');
                    }
                    return;
                }
                console.log('🔗 ✅ qt object found:', qt);
                console.log('🔗 qt properties:', Object.keys(qt));
                
                // Step 2: Check webChannelTransport availability
                console.log('🔗 Step 2: Checking webChannelTransport availability...');
                if (typeof qt.webChannelTransport === 'undefined') {
                    console.warn('🔗 ❌ qt.webChannelTransport not available');
                    console.log('🔗 qt object contents:', qt);
                    this.retryCount++;
                    if (this.retryCount < this.maxRetries) {
                        console.log('🔗 ⏰ Retrying in 500ms...');
                        setTimeout(() => this.init(), 500);
                    } else {
                        console.error('🔗 ❌ FATAL: Failed to find webChannelTransport after', this.maxRetries, 'attempts');
                    }
                    return;
                }
                console.log('🔗 ✅ webChannelTransport found:', qt.webChannelTransport);
                
                // Step 3: Check QWebChannel availability
                console.log('🔗 Step 3: Checking QWebChannel availability...');
                if (typeof QWebChannel === 'undefined') {
                    console.error('🔗 ❌ QWebChannel not defined - qwebchannel.js may not be loaded');
                    console.log('🔗 Available globals:', Object.keys(window).filter(k => k.includes('Web') || k.includes('Channel')));
                    this.retryCount++;
                    if (this.retryCount < this.maxRetries) {
                        console.log('🔗 ⏰ Retrying in 1000ms...');
                        setTimeout(() => this.init(), 1000);
                    } else {
                        console.error('🔗 ❌ FATAL: QWebChannel not available after', this.maxRetries, 'attempts');
                    }
                    return;
                }
                console.log('🔗 ✅ QWebChannel found:', QWebChannel);
                
                // Step 4: Create QWebChannel
                console.log('🔗 Step 4: Creating QWebChannel instance...');
                try {
                    new QWebChannel(qt.webChannelTransport, (channel) => {
                        console.log('🔗 ✅ QWebChannel created successfully!');
                        console.log('🔗 Channel object:', channel);
                        console.log('🔗 Channel properties:', Object.keys(channel));
                        
                        this.channel = channel;
                        
                        // Step 5: Check available objects
                        console.log('🔗 Step 5: Checking available objects...');
                        console.log('🔗 channel.objects:', channel.objects);
                        console.log('🔗 Available object names:', Object.keys(channel.objects));
                        console.log('🔗 Available object count:', Object.keys(channel.objects).length);
                        
                        // Step 6: Get Python bridge
                        console.log('🔗 Step 6: Getting Python bridge object...');
                        this.pythonBridge = channel.objects.pythonBridge;
                        
                        if (this.pythonBridge) {
                            console.log('🔗 ✅ Python bridge found!');
                            console.log('🔗 Python bridge object:', this.pythonBridge);
                            console.log('🔗 Python bridge methods:', Object.getOwnPropertyNames(this.pythonBridge));
                            this.connected = true;
                            this.testConnection();
                        } else {
                            console.error('🔗 ❌ Python bridge not found in channel.objects');
                            console.log('🔗 Expected: pythonBridge');
                            console.log('🔗 Available:', Object.keys(channel.objects));
                            
                            // Try alternative names
                            const alternatives = ['bridge', 'python_bridge', 'PythonBridge'];
                            for (const alt of alternatives) {
                                if (channel.objects[alt]) {
                                    console.log('🔗 ⚠️ Found alternative bridge:', alt);
                                    this.pythonBridge = channel.objects[alt];
                                    this.connected = true;
                                    this.testConnection();
                                    return;
                                }
                            }
                            
                            this.retryCount++;
                            if (this.retryCount < this.maxRetries) {
                                console.log('🔗 ⏰ Retrying in 1000ms...');
                                setTimeout(() => this.init(), 1000);
                            } else {
                                console.error('🔗 ❌ FATAL: Python bridge not found after', this.maxRetries, 'attempts');
                            }
                        }
                    });
                } catch (error) {
                    console.error('🔗 ❌ Error creating QWebChannel:', error);
                    console.error('🔗 Error details:', error.message, error.stack);
                    this.retryCount++;
                    if (this.retryCount < this.maxRetries) {
                        console.log('🔗 ⏰ Retrying in 1000ms...');
                        setTimeout(() => this.init(), 1000);
                    }
                }
            },
            
            testConnection: function() {
                console.log('🔗 === Testing Bridge Connection ===');
                console.log('🔗 Connected:', this.connected);
                console.log('🔗 Python bridge:', this.pythonBridge);
                
                if (this.pythonBridge) {
                    console.log('🔗 Available methods:', Object.getOwnPropertyNames(this.pythonBridge));
                    
                    if (typeof this.pythonBridge.test_connection === 'function') {
                        console.log('🔗 ✅ test_connection method found, calling...');
                        try {
                            this.pythonBridge.test_connection('JavaScript bridge test message');
                            console.log('🔗 ✅ Test message sent to Python successfully');
                        } catch (error) {
                            console.error('🔗 ❌ Error calling test_connection:', error);
                        }
                    } else {
                        console.error('🔗 ❌ test_connection method not available');
                        console.log('🔗 Available methods:', Object.getOwnPropertyNames(this.pythonBridge));
                    }
                } else {
                    console.error('🔗 ❌ Python bridge not available for testing');
                }
            },
            
            sendMessage: function(messageType, data) {
                console.log('🔗 === Sending Message ===');
                console.log('🔗 Type:', messageType);
                console.log('🔗 Data:', data);
                console.log('🔗 Connected:', this.connected);
                console.log('🔗 Bridge available:', !!this.pythonBridge);
                
                if (this.connected && this.pythonBridge) {
                    try {
                        if (typeof this.pythonBridge.receive_message === 'function') {
                            this.pythonBridge.receive_message(messageType, JSON.stringify(data));
                            console.log('🔗 ✅ Message sent successfully');
                        } else {
                            console.error('🔗 ❌ receive_message method not available');
                        }
                    } catch (error) {
                        console.error('🔗 ❌ Error sending message:', error);
                    }
                } else {
                    console.error('🔗 ❌ Bridge not connected, cannot send message');
                    console.log('🔗 Connection state - connected:', this.connected, 'bridge:', !!this.pythonBridge);
                }
            },
            
            // 🔥 FIX: Add sendToPython method that hf_test.html expects
            sendToPython: function(messageType, data) {
                console.log('🔗 === sendToPython called ===');
                console.log('🔗 Type:', messageType);
                console.log('🔗 Data:', data);
                
                // Delegate to sendMessage with proper error handling
                try {
                    this.sendMessage(messageType, data);
                    console.log('🔗 ✅ sendToPython completed successfully');
                } catch (error) {
                    console.error('🔗 ❌ sendToPython failed:', error);
                    throw error;
                }
            },
            
            // 🔥 FIX: Add onMessage method for callback registration
            onMessage: function(messageType, callback) {
                console.log('🔗 === onMessage callback registered ===');
                console.log('🔗 Message type:', messageType);
                console.log('🔗 Callback:', typeof callback);
                
                // Store callback for later use
                if (!this.messageCallbacks) {
                    this.messageCallbacks = {};
                }
                this.messageCallbacks[messageType] = callback;
                console.log('🔗 ✅ Callback registered for:', messageType);
            },
            
            // 🔥 FIX: Add method to trigger callbacks when messages are received
            triggerCallback: function(messageType, data) {
                console.log('🔗 === triggerCallback called ===');
                console.log('🔗 Message type:', messageType);
                console.log('🔗 Data:', data);
                
                if (this.messageCallbacks && this.messageCallbacks[messageType]) {
                    try {
                        console.log('🔗 ✅ Calling registered callback for:', messageType);
                        this.messageCallbacks[messageType](data);
                    } catch (error) {
                        console.error('🔗 ❌ Error in callback:', error);
                    }
                } else {
                    console.warn('🔗 ⚠️ No callback registered for:', messageType);
                }
            },
            
            getStatus: function() {
                return {
                    connected: this.connected,
                    retryCount: this.retryCount,
                    hasPythonBridge: !!this.pythonBridge,
                    hasChannel: !!this.channel,
                    qtAvailable: typeof qt !== 'undefined',
                    webChannelTransportAvailable: typeof qt !== 'undefined' && typeof qt.webChannelTransport !== 'undefined',
                    QWebChannelAvailable: typeof QWebChannel !== 'undefined'
                };
            }
        };
        
        // Start initialization
        console.log('🔗 Starting AgentBridge initialization...');
        window.AgentBridge.init();
        
        // Add global status check function
        window.checkBridgeStatus = function() {
            console.log('🔗 === Bridge Status ===');
            const status = window.AgentBridge.getStatus();
            for (const [key, value] of Object.entries(status)) {
                console.log('🔗', key + ':', value);
            }
            return status;
        };
        
        console.log('🔗 === JavaScript Bridge Setup Complete ===');
        """
        
        # Inject QWebChannel first, then AgentBridge
        combined_js = qwebchannel_injection + "\n" + js_code
        self.web_view.page().runJavaScript(combined_js, self._on_js_injection_complete)
    
    def _on_js_injection_complete(self, result):
        """Handle JavaScript injection completion"""
        bridge_log(f"JavaScript injection complete: {result}", "SUCCESS")
