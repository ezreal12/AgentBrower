#!/usr/bin/env python3
"""
Unit tests for refactored bridge components
"""

import pytest
import sys
import os
from unittest.mock import Mock, patch, MagicMock

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from communication.python_bridge import PythonBridge, MLRequestHandler, bridge_log
from communication.bridge_refactored import WebChannelBridge, BridgeManager


class TestPythonBridge:
    """Test cases for PythonBridge class"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.bridge = PythonBridge()
        self.mock_web_view = Mock()
        
    def test_initialization(self):
        """Test bridge initialization"""
        assert self.bridge._connected == False
        assert self.bridge._message_counter == 0
        assert self.bridge._web_view is None
        
    def test_set_web_view(self):
        """Test setting web view"""
        self.bridge.set_web_view(self.mock_web_view)
        assert self.bridge._web_view == self.mock_web_view
        
    def test_connected_property(self):
        """Test connected property"""
        assert self.bridge.connected == False
        self.bridge._connected = True
        assert self.bridge.connected == True
        
    def test_connection_test_message(self):
        """Test connection test message handling"""
        result = self.bridge.receive_message("connection_test", "test_data")
        assert result == "Connection successful"
        assert self.bridge._connected == True
        assert self.bridge._message_counter == 1
        
    def test_echo_test(self):
        """Test echo functionality"""
        result = self.bridge.echo_test("hello")
        assert result == "Echo: hello"
        
    def test_test_connection(self):
        """Test connection test method"""
        result = self.bridge.test_connection("test_message")
        assert result == "Connection test successful"
        assert self.bridge._connected == True
        
    def test_get_status(self):
        """Test status retrieval"""
        import json
        status_json = self.bridge.get_status()
        status = json.loads(status_json)
        
        assert "connected" in status
        assert "message_count" in status
        assert "timestamp" in status
        assert status["connected"] == False
        assert status["message_count"] == 0


class TestMLRequestHandler:
    """Test cases for MLRequestHandler class"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.mock_bridge = Mock()
        self.handler = MLRequestHandler(self.mock_bridge)
        
    @patch('communication.python_bridge.get_smollm3_service')
    def test_hf_status_request(self, mock_get_service):
        """Test HuggingFace status request"""
        # Mock SmolLM3 service
        mock_service = Mock()
        mock_service.get_status.return_value = {"is_loaded": True, "model_name": "SmolLM3-3B"}
        mock_get_service.return_value = mock_service
        
        # Test status request
        self.handler.handle_ml_request("hf_status_request", {})
        
        # Verify service was called
        mock_service.get_status.assert_called_once()
        
        # Verify response was sent
        self.mock_bridge.send_to_javascript.assert_called_once()
        call_args = self.mock_bridge.send_to_javascript.call_args
        assert call_args[0][0] == "hf_status_response"
        
    @patch('communication.python_bridge.get_smollm3_service')
    def test_hf_load_model(self, mock_get_service):
        """Test model loading request"""
        # Mock SmolLM3 service
        mock_service = Mock()
        mock_service.load_model.return_value = {
            "success": True,
            "load_time": 2.5,
            "model_params": 3000000000
        }
        mock_get_service.return_value = mock_service
        
        # Test model loading
        parameters = {"model_key": "smollm3"}
        self.handler.handle_ml_request("hf_load_model", parameters)
        
        # Verify service was called
        mock_service.load_model.assert_called_once()
        
        # Verify success response was sent
        self.mock_bridge.send_to_javascript.assert_called_once()
        call_args = self.mock_bridge.send_to_javascript.call_args
        assert call_args[0][0] == "hf_model_loaded"


class TestWebChannelBridge:
    """Test cases for WebChannelBridge class"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.mock_web_view = Mock()
        self.mock_page = Mock()
        self.mock_web_view.page.return_value = self.mock_page
        
    @patch('communication.bridge_refactored.QWebChannel')
    def test_initialization(self, mock_qwebchannel):
        """Test bridge initialization"""
        bridge = WebChannelBridge(self.mock_web_view)
        
        assert bridge.web_view == self.mock_web_view
        assert bridge.python_bridge is not None
        assert bridge.ml_handler is not None
        assert bridge.channel is not None
        
    @patch('communication.bridge_refactored.QWebChannel')
    def test_setup_channel(self, mock_qwebchannel):
        """Test channel setup"""
        mock_channel = Mock()
        mock_qwebchannel.return_value = mock_channel
        
        bridge = WebChannelBridge(self.mock_web_view)
        
        # Verify channel was created and configured
        mock_qwebchannel.assert_called_once()
        self.mock_page.setWebChannel.assert_called_once_with(mock_channel)
        mock_channel.registerObject.assert_called_once_with("pythonBridge", bridge.python_bridge)
        
    def test_get_bridge(self):
        """Test getting bridge object"""
        with patch('communication.bridge_refactored.QWebChannel'):
            bridge = WebChannelBridge(self.mock_web_view)
            assert bridge.get_bridge() == bridge.python_bridge


class TestBridgeManager:
    """Test cases for BridgeManager class"""
    
    def setup_method(self):
        """Setup test fixtures"""
        self.manager = BridgeManager()
        self.mock_web_view = Mock()
        
    @patch('communication.bridge_refactored.WebChannelBridge')
    def test_create_bridge(self, mock_bridge_class):
        """Test bridge creation"""
        mock_bridge = Mock()
        mock_bridge_class.return_value = mock_bridge
        
        result = self.manager.create_bridge(self.mock_web_view)
        
        assert result == mock_bridge
        assert self.manager.bridge == mock_bridge
        assert self.manager.web_view == self.mock_web_view
        mock_bridge_class.assert_called_once_with(self.mock_web_view)
        
    def test_destroy_bridge(self):
        """Test bridge destruction"""
        self.manager.bridge = Mock()
        self.manager.web_view = Mock()
        
        self.manager.destroy_bridge()
        
        assert self.manager.bridge is None
        assert self.manager.web_view is None
        
    def test_get_bridge(self):
        """Test getting bridge"""
        mock_bridge = Mock()
        self.manager.bridge = mock_bridge
        
        assert self.manager.get_bridge() == mock_bridge


class TestBridgeLog:
    """Test cases for bridge_log function"""
    
    @patch('builtins.print')
    def test_bridge_log_default(self, mock_print):
        """Test bridge log with default parameters"""
        bridge_log("test message")
        
        mock_print.assert_called_once()
        call_args = mock_print.call_args[0][0]
        assert "BRIDGE-INFO" in call_args
        assert "test message" in call_args
        
    @patch('builtins.print')
    def test_bridge_log_custom_type(self, mock_print):
        """Test bridge log with custom log type"""
        bridge_log("error message", "ERROR")
        
        mock_print.assert_called_once()
        call_args = mock_print.call_args[0][0]
        assert "BRIDGE-ERROR" in call_args
        assert "error message" in call_args


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
