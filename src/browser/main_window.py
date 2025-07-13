#!/usr/bin/env python3
"""
AgentBrowser - Main Window Component
Main application window with browser interface and navigation controls.
"""

import sys
import os
import datetime

# Add the src directory to the Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from PySide6.QtWidgets import (
    QMainWindow, QToolBar, QLineEdit, QPushButton, QHBoxLayout, 
    QVBoxLayout, QWidget, QStatusBar, QProgressBar, QLabel
)
from PySide6.QtCore import Qt, QUrl, Slot
from PySide6.QtGui import QAction, QIcon, QKeySequence

from .web_view import CustomWebEngineView
from .enhanced_web_page import EnhancedWebEnginePage
from communication.bridge_fixed import WebChannelBridge
from ml import HuggingFaceService, ModelLoader


def debug_log(message, log_type="INFO"):
    """Enhanced debug logging with timestamp and type"""
    timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"🐍 [{timestamp}] PY-{log_type}: {message}")


class MainWindow(QMainWindow):
    """Main browser window with navigation controls"""
    
    def __init__(self):
        super().__init__()
        self.web_view = None
        self.enhanced_page = None
        self.url_bar = None
        self.progress_bar = None
        self.status_label = None
        self.bridge = None  # QWebChannel bridge
        self.hf_service = None  # HuggingFace service (Phase 3)
        self.model_loader = None  # Model loader (Phase 3)
        
        debug_log("MainWindow initialization started", "INIT")
        
        self.init_ui()
        self.setup_huggingface_service()  # Phase 3
        self.connect_signals()
        
        # Setup bridge after UI is fully initialized
        debug_log("Setting up bridge after UI initialization", "INFO")
        self.setup_bridge()
        
        self.load_default_page()
    
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("AgentBrowser - Phase 1")
        self.setGeometry(100, 100, 1200, 800)
        
        # Create central widget and layout
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Create navigation toolbar
        self.create_navigation_toolbar()
        
        # Create enhanced web page
        self.enhanced_page = EnhancedWebEnginePage()
        
        # Create web view with enhanced page
        self.web_view = CustomWebEngineView()
        self.web_view.setPage(self.enhanced_page)
        layout.addWidget(self.web_view)
        
        # Create status bar
        self.create_status_bar()
    
    def create_navigation_toolbar(self):
        """Create navigation toolbar with controls"""
        toolbar = QToolBar("Navigation")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)
        
        # Back button
        back_action = QAction("← Back", self)
        back_action.setShortcut(QKeySequence.Back)
        back_action.triggered.connect(self.go_back)
        toolbar.addAction(back_action)
        self.back_action = back_action
        
        # Forward button
        forward_action = QAction("Forward →", self)
        forward_action.setShortcut(QKeySequence.Forward)
        forward_action.triggered.connect(self.go_forward)
        toolbar.addAction(forward_action)
        self.forward_action = forward_action
        
        # Reload button
        reload_action = QAction("⟳ Reload", self)
        reload_action.setShortcut(QKeySequence.Refresh)
        reload_action.triggered.connect(self.reload_page)
        toolbar.addAction(reload_action)
        
        # URL bar
        self.url_bar = QLineEdit()
        self.url_bar.setPlaceholderText("Enter URL here...")
        self.url_bar.returnPressed.connect(self.navigate_to_url)
        toolbar.addWidget(self.url_bar)
        
        # Go button
        go_button = QPushButton("Go")
        go_button.clicked.connect(self.navigate_to_url)
        toolbar.addWidget(go_button)
        
        # Home button
        home_action = QAction("🏠 Home", self)
        home_action.triggered.connect(self.go_home)
        toolbar.addAction(home_action)
        
        # Test Bridge button (Phase 2)
        test_bridge_action = QAction("🔗 Test Bridge", self)
        test_bridge_action.triggered.connect(self.load_test_page)
        toolbar.addAction(test_bridge_action)
        
        # HuggingFace Test button (Phase 3)
        hf_test_action = QAction("🤗 HF Test", self)
        hf_test_action.triggered.connect(self.load_hf_test_page)
        toolbar.addAction(hf_test_action)
    
    def create_status_bar(self):
        """Create status bar with progress indicator"""
        self.status_label = QLabel("Ready")
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMaximum(100)
        
        status_bar = QStatusBar()
        status_bar.addWidget(self.status_label)
        status_bar.addPermanentWidget(self.progress_bar)
        self.setStatusBar(status_bar)
    
    def connect_signals(self):
        """Connect signals from web view to UI updates"""
        if self.web_view:
            self.web_view.url_changed.connect(self.on_url_changed)
            self.web_view.title_changed.connect(self.on_title_changed)
            self.web_view.page_loaded.connect(self.on_page_loaded)
            self.web_view.loading_progress.connect(self.on_loading_progress)
            self.web_view.loadStarted.connect(self.on_load_started)
        
        # Connect bridge signals (Phase 2)
        if self.bridge:
            python_bridge = self.bridge.get_bridge()
            python_bridge.message_received.connect(self.on_bridge_message)
            python_bridge.ml_request_received.connect(self.on_ml_request)
            python_bridge.browser_command_received.connect(self.on_browser_command)
        
        # Connect HuggingFace service signals (Phase 3)
        if self.hf_service:
            self.hf_service.model_loaded.connect(self.on_hf_model_loaded)
            self.hf_service.inference_completed.connect(self.on_hf_inference_completed)
            self.hf_service.service_status.connect(self.on_hf_service_status)
            self.hf_service.error_occurred.connect(self.on_hf_error)
        
        if self.model_loader:
            self.model_loader.model_status_changed.connect(self.on_model_status_changed)
    
    def setup_bridge(self):
        """Setup QWebChannel bridge for Python ↔ JavaScript communication"""
        try:
            debug_log("Setting up QWebChannel bridge", "INIT")
            
            if self.web_view:
                debug_log("Web view is available, creating bridge", "INFO")
                
                # Import bridge module with error handling
                try:
                    from communication.bridge_fixed import WebChannelBridge
                    debug_log("Bridge_fixed module imported successfully", "SUCCESS")
                except ImportError as e:
                    debug_log(f"Failed to import bridge_fixed module: {e}", "ERROR")
                    return
                
                # Create bridge instance with detailed error handling
                try:
                    debug_log("Creating WebChannelBridge instance", "ACTION")
                    self.bridge = WebChannelBridge(self.web_view)
                    debug_log("QWebChannel bridge created successfully", "SUCCESS")
                except Exception as e:
                    debug_log(f"Failed to create WebChannelBridge: {e}", "ERROR")
                    print(f"Bridge creation error: {e}")
                    import traceback
                    traceback.print_exc()
                    return
                
                debug_log("QWebChannel bridge setup completed successfully", "SUCCESS")
                
                # Inject JavaScript bridge code after page loads
                self.web_view.page_loaded.connect(self.inject_bridge_js)
                debug_log("Page load signal connected to bridge injection", "INFO")
                
                # Also setup bridge immediately if page is already loaded
                if self.web_view.url().toString() != "about:blank":
                    debug_log("Page already loaded, setting up bridge immediately", "INFO")
                    from PySide6.QtCore import QTimer
                    QTimer.singleShot(500, lambda: self._delayed_bridge_injection())
                
            else:
                debug_log("Web view not available for bridge setup", "ERROR")
                
        except Exception as e:
            debug_log(f"Error setting up QWebChannel bridge: {e}", "ERROR")
            print(f"Error setting up QWebChannel bridge: {e}")
            import traceback
            traceback.print_exc()
            if self.status_label:
                self.status_label.setText(f"Bridge setup failed: {e}")
    
    def inject_bridge_js(self, success):
        """Inject JavaScript bridge code when page loads"""
        debug_log(f"Page load completed, success: {success}", "INFO")
        
        if success and self.bridge:
            debug_log("Injecting JavaScript bridge code", "ACTION")
            # Small delay to ensure page is fully loaded
            from PySide6.QtCore import QTimer
            QTimer.singleShot(1000, lambda: self._delayed_bridge_injection())
        else:
            debug_log(f"Bridge injection skipped - success: {success}, bridge: {bool(self.bridge)}", "WARNING")
    
    def _delayed_bridge_injection(self):
        """Delayed bridge injection with additional debugging"""
        debug_log("Executing delayed bridge injection", "ACTION")
        if self.bridge:
            self.bridge.inject_javascript_bridge()
            debug_log("Bridge injection completed", "SUCCESS")
        else:
            debug_log("Bridge object not available for injection", "ERROR")
    
    def setup_huggingface_service(self):
        """Setup HuggingFace service for Phase 3"""
        try:
            print("Setting up HuggingFace service...")
            
            # Initialize model loader
            self.model_loader = ModelLoader()
            
            # Initialize HuggingFace service
            self.hf_service = HuggingFaceService()
            
            print("HuggingFace service setup completed successfully")
            
        except Exception as e:
            print(f"Error setting up HuggingFace service: {e}")
            if self.status_label:
                self.status_label.setText(f"HF setup failed: {e}")
    
    def load_default_page(self):
        """Load default page on startup"""
        default_url = "https://www.google.com"
        self.navigate_to_url_string(default_url)
    
    @Slot()
    def navigate_to_url(self):
        """Navigate to URL from URL bar"""
        url = self.url_bar.text().strip()
        if url:
            self.navigate_to_url_string(url)
    
    def navigate_to_url_string(self, url):
        """Navigate to a specific URL string"""
        debug_log(f"Navigating to URL: {url}", "ACTION")
        
        if self.web_view:
            self.web_view.navigate_to_url(url)
            self.url_bar.setText(url)
        else:
            debug_log("Web view not available for navigation", "ERROR")
    
    @Slot()
    def go_back(self):
        """Go back in browser history"""
        if self.web_view:
            self.web_view.go_back()
    
    @Slot()
    def go_forward(self):
        """Go forward in browser history"""
        if self.web_view:
            self.web_view.go_forward()
    
    @Slot()
    def reload_page(self):
        """Reload current page"""
        if self.web_view:
            self.web_view.reload_page()
    
    @Slot()
    def go_home(self):
        """Go to home page"""
        self.navigate_to_url_string("https://www.google.com")
    
    @Slot(QUrl)
    def on_url_changed(self, url):
        """Handle URL change"""
        self.url_bar.setText(url.toString())
        self.update_navigation_buttons()
    
    @Slot(str)
    def on_title_changed(self, title):
        """Handle title change"""
        self.setWindowTitle(f"AgentBrowser - {title}")
    
    @Slot(bool)
    def on_page_loaded(self, success):
        """Handle page load completion"""
        if success:
            self.status_label.setText("Page loaded successfully")
        else:
            self.status_label.setText("Page load failed")
        
        self.progress_bar.setVisible(False)
        self.update_navigation_buttons()
    
    @Slot(int)
    def on_loading_progress(self, progress):
        """Handle loading progress"""
        self.progress_bar.setValue(progress)
        self.status_label.setText(f"Loading... {progress}%")
    
    @Slot()
    def on_load_started(self):
        """Handle load start"""
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.status_label.setText("Loading...")
    
    def update_navigation_buttons(self):
        """Update navigation button states"""
        if self.web_view:
            self.back_action.setEnabled(self.web_view.can_go_back())
            self.forward_action.setEnabled(self.web_view.can_go_forward())
    
    # Phase 2: QWebChannel Bridge Methods
    
    @Slot()
    def load_test_page(self):
        """Load the bridge test page"""
        debug_log("Loading bridge test page", "ACTION")
        
        import os
        test_page_path = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'test_page.html')
        test_page_abs_path = os.path.abspath(test_page_path)
        
        # Check if file exists
        if not os.path.exists(test_page_abs_path):
            debug_log(f"Test page file not found: {test_page_abs_path}", "ERROR")
            self.status_label.setText("Test page file not found")
            return
        
        # Use QUrl.fromLocalFile() for proper local file URL handling
        test_page_qurl = QUrl.fromLocalFile(test_page_abs_path)
        test_page_url = test_page_qurl.toString()
        
        debug_log(f"Test page path: {test_page_abs_path}", "DEBUG")
        debug_log(f"Test page QUrl: {test_page_url}", "DEBUG")
        debug_log(f"QUrl isValid: {test_page_qurl.isValid()}", "DEBUG")
        debug_log(f"QUrl isLocalFile: {test_page_qurl.isLocalFile()}", "DEBUG")
        
        # Load the page using QUrl object directly
        self.web_view.load(test_page_qurl)
    
    @Slot(str, str)
    def on_bridge_message(self, message_type, data):
        """Handle generic bridge messages"""
        print(f"Bridge message received: {message_type} - {data}")
        self.status_label.setText(f"Bridge: {message_type}")
        
        # Handle specific message types
        if message_type == "status_request":
            if self.bridge:
                python_bridge = self.bridge.get_bridge()
                python_bridge.send_status("test", "Status update from Python")
    
    @Slot(str, dict)
    def on_ml_request(self, task_type, parameters):
        """Handle ML request from JavaScript"""
        print(f"ML request received: {task_type} - {parameters}")
        self.status_label.setText(f"ML Request: {task_type}")
        
        # Simulate ML processing (Phase 2 - basic response)
        request_id = parameters.get("request_id", "unknown")
        
        # Simple mock response for Phase 2
        mock_result = {
            "request_id": request_id,
            "task_type": task_type,
            "status": "completed",
            "result": {
                "message": f"Mock ML result for {task_type}",
                "confidence": 0.85,
                "processing_time": 0.1
            },
            "timestamp": "2024-01-01T12:00:00Z"
        }
        
        # Send result back to JavaScript
        if self.bridge:
            python_bridge = self.bridge.get_bridge()
            python_bridge.send_ml_result(request_id, mock_result)
    
    @Slot(str, dict)
    def on_browser_command(self, command, parameters):
        """Handle browser command from JavaScript"""
        print(f"Browser command received: {command} - {parameters}")
        self.status_label.setText(f"Browser Command: {command}")
        
        # Handle specific browser commands
        if command == "navigate":
            url = parameters.get("url", "")
            if url:
                self.navigate_to_url_string(url)
        
        elif command == "reload":
            self.reload_page()
        
        elif command == "back":
            self.go_back()
        
        elif command == "forward":
            self.go_forward()
        
        elif command == "test_command":
            print("Test browser command executed successfully")
        
        else:
            print(f"Unknown browser command: {command}")
    
    # Phase 3: HuggingFace Service Methods
    
    @Slot()
    def load_hf_test_page(self):
        """Load the HuggingFace test page"""
        debug_log("Loading HuggingFace test page", "ACTION")
        
        import os
        hf_test_path = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'hf_test.html')
        hf_test_abs_path = os.path.abspath(hf_test_path)
        
        # Check if file exists
        if not os.path.exists(hf_test_abs_path):
            debug_log(f"HF test page file not found: {hf_test_abs_path}", "ERROR")
            self.status_label.setText("HF test page file not found")
            return
        
        # Use QUrl.fromLocalFile() for proper local file URL handling
        hf_test_qurl = QUrl.fromLocalFile(hf_test_abs_path)
        hf_test_url = hf_test_qurl.toString()
        
        debug_log(f"HF test page path: {hf_test_abs_path}", "DEBUG")
        debug_log(f"HF test page QUrl: {hf_test_url}", "DEBUG")
        debug_log(f"QUrl isValid: {hf_test_qurl.isValid()}", "DEBUG")
        debug_log(f"QUrl isLocalFile: {hf_test_qurl.isLocalFile()}", "DEBUG")
        
        # Load the page using QUrl object directly
        self.web_view.load(hf_test_qurl)
    
    @Slot(str, bool, str)
    def on_hf_model_loaded(self, model_name, success, message):
        """Handle HuggingFace model loaded signal"""
        print(f"HF Model loaded: {model_name} - Success: {success} - {message}")
        if success:
            self.status_label.setText(f"Model loaded: {model_name}")
        else:
            self.status_label.setText(f"Model load failed: {model_name}")
    
    @Slot(str, dict)
    def on_hf_inference_completed(self, request_id, result):
        """Handle HuggingFace inference completed signal"""
        print(f"HF Inference completed: {request_id} - {result}")
        self.status_label.setText(f"Inference completed: {request_id}")
        
        # Send result to JavaScript via bridge
        if self.bridge:
            python_bridge = self.bridge.get_bridge()
            python_bridge.send_to_javascript.emit(f"hf_result_{request_id}", result)
    
    @Slot(str, str)
    def on_hf_service_status(self, status_type, message):
        """Handle HuggingFace service status updates"""
        print(f"HF Service status: {status_type} - {message}")
        self.status_label.setText(f"HF: {message}")
    
    @Slot(str, str)
    def on_hf_error(self, error_type, error_message):
        """Handle HuggingFace service errors"""
        print(f"HF Error: {error_type} - {error_message}")
        self.status_label.setText(f"HF Error: {error_message}")
    
    @Slot(str, str, str)
    def on_model_status_changed(self, model_key, status, message):
        """Handle model status changes"""
        print(f"Model status changed: {model_key} - {status} - {message}")
        
        # Send status update to JavaScript
        if self.bridge:
            python_bridge = self.bridge.get_bridge()
            python_bridge.send_to_javascript.emit("hf_model_status", {
                'model_key': model_key,
                'status': status,
                'message': message
            })
