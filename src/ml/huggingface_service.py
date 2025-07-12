#!/usr/bin/env python3
"""
AgentBrowser - HuggingFace Service
Phase 3: HuggingFace integration and verification in browser
"""

import os
import logging
import threading
import time
from typing import Dict, List, Optional, Any, Union
from datetime import datetime

try:
    from transformers import (
        AutoTokenizer, AutoModel, AutoModelForSequenceClassification,
        pipeline, Pipeline
    )
    from transformers.utils import logging as transformers_logging
    import torch
    HUGGINGFACE_AVAILABLE = True
except ImportError as e:
    HUGGINGFACE_AVAILABLE = False
    print(f"HuggingFace not available: {e}")

from PySide6.QtCore import QObject, Signal, QThread, QMutex, QMutexLocker

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Set transformers logging level
if HUGGINGFACE_AVAILABLE:
    transformers_logging.set_verbosity_error()


class HuggingFaceWorker(QThread):
    """Worker thread for HuggingFace model operations"""
    
    # Signals
    model_loaded = Signal(str, bool, str)  # model_name, success, message
    inference_completed = Signal(str, dict)  # request_id, result
    error_occurred = Signal(str, str)  # error_type, error_message
    
    def __init__(self):
        super().__init__()
        self.mutex = QMutex()
        self.tasks = []
        self.models = {}
        self.pipelines = {}
        self.running = True
        
    def add_task(self, task_type: str, task_data: Dict[str, Any]):
        """Add a task to the worker queue"""
        with QMutexLocker(self.mutex):
            self.tasks.append({
                'type': task_type,
                'data': task_data,
                'timestamp': datetime.now().isoformat()
            })
    
    def stop(self):
        """Stop the worker thread"""
        self.running = False
        self.quit()
        self.wait()
    
    def run(self):
        """Main worker thread loop"""
        while self.running:
            tasks_to_process = []
            
            with QMutexLocker(self.mutex):
                tasks_to_process = self.tasks.copy()
                self.tasks.clear()
            
            for task in tasks_to_process:
                try:
                    self.process_task(task)
                except Exception as e:
                    logger.error(f"Error processing task: {e}")
                    self.error_occurred.emit("task_processing", str(e))
            
            # Sleep briefly to prevent busy waiting
            self.msleep(100)
    
    def process_task(self, task: Dict[str, Any]):
        """Process a single task"""
        task_type = task['type']
        task_data = task['data']
        
        if task_type == 'load_model':
            self.load_model(task_data)
        elif task_type == 'run_inference':
            self.run_inference(task_data)
        else:
            logger.warning(f"Unknown task type: {task_type}")
    
    def load_model(self, task_data: Dict[str, Any]):
        """Load a HuggingFace model"""
        model_name = task_data.get('model_name', '')
        task_type = task_data.get('task_type', 'feature-extraction')
        
        try:
            logger.info(f"Loading model: {model_name}")
            
            # Create pipeline
            pipe = pipeline(
                task_type,
                model=model_name,
                device=-1,  # Use CPU
                return_all_scores=True if task_type == 'text-classification' else False
            )
            
            self.pipelines[model_name] = pipe
            self.model_loaded.emit(model_name, True, f"Model {model_name} loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading model {model_name}: {e}")
            self.model_loaded.emit(model_name, False, f"Error loading model: {str(e)}")
    
    def run_inference(self, task_data: Dict[str, Any]):
        """Run inference on loaded model"""
        request_id = task_data.get('request_id', '')
        model_name = task_data.get('model_name', '')
        text = task_data.get('text', '')
        task_type = task_data.get('task_type', 'text-classification')
        
        try:
            if model_name not in self.pipelines:
                raise ValueError(f"Model {model_name} not loaded")
            
            pipe = self.pipelines[model_name]
            
            # Run inference
            start_time = time.time()
            result = pipe(text)
            processing_time = time.time() - start_time
            
            # Format result
            formatted_result = {
                'request_id': request_id,
                'model_name': model_name,
                'task_type': task_type,
                'input_text': text,
                'result': result,
                'processing_time': processing_time,
                'timestamp': datetime.now().isoformat()
            }
            
            self.inference_completed.emit(request_id, formatted_result)
            
        except Exception as e:
            logger.error(f"Error running inference: {e}")
            self.error_occurred.emit("inference_error", str(e))


class HuggingFaceService(QObject):
    """Main HuggingFace service for browser integration"""
    
    # Signals
    model_loaded = Signal(str, bool, str)  # model_name, success, message
    inference_completed = Signal(str, dict)  # request_id, result
    service_status = Signal(str, str)  # status_type, message
    error_occurred = Signal(str, str)  # error_type, error_message
    
    def __init__(self):
        super().__init__()
        self.worker = None
        self.available_models = {
            'sentiment': 'distilbert-base-uncased-finetuned-sst-2-english',
            'emotion': 'j-hartmann/emotion-english-distilroberta-base',
            'toxic': 'unitary/toxic-bert'
        }
        self.setup_service()
    
    def setup_service(self):
        """Setup the HuggingFace service"""
        try:
            if not HUGGINGFACE_AVAILABLE:
                raise ImportError("HuggingFace transformers not available")
            
            # Check if CUDA is available
            device = "cuda" if torch.cuda.is_available() else "cpu"
            logger.info(f"Using device: {device}")
            
            # Create worker thread
            self.worker = HuggingFaceWorker()
            self.worker.model_loaded.connect(self.model_loaded.emit)
            self.worker.inference_completed.connect(self.inference_completed.emit)
            self.worker.error_occurred.connect(self.error_occurred.emit)
            
            # Start worker
            self.worker.start()
            
            self.service_status.emit("ready", "HuggingFace service initialized successfully")
            logger.info("HuggingFace service setup completed")
            
        except Exception as e:
            logger.error(f"Error setting up HuggingFace service: {e}")
            self.service_status.emit("error", f"Service setup failed: {str(e)}")
            raise
    
    def load_model(self, model_name: str, task_type: str = 'text-classification'):
        """Load a HuggingFace model"""
        if not self.worker:
            self.error_occurred.emit("service_error", "Worker not initialized")
            return
        
        task_data = {
            'model_name': model_name,
            'task_type': task_type
        }
        
        self.worker.add_task('load_model', task_data)
        self.service_status.emit("loading", f"Loading model: {model_name}")
    
    def run_inference(self, request_id: str, model_name: str, text: str, task_type: str = 'text-classification'):
        """Run inference on text"""
        if not self.worker:
            self.error_occurred.emit("service_error", "Worker not initialized")
            return
        
        task_data = {
            'request_id': request_id,
            'model_name': model_name,
            'text': text,
            'task_type': task_type
        }
        
        self.worker.add_task('run_inference', task_data)
        self.service_status.emit("processing", f"Running inference for request: {request_id}")
    
    def get_available_models(self) -> Dict[str, str]:
        """Get available models"""
        return self.available_models.copy()
    
    def test_basic_functionality(self) -> bool:
        """Test basic HuggingFace functionality"""
        try:
            # Test model loading
            test_model = 'distilbert-base-uncased-finetuned-sst-2-english'
            
            # Create a simple pipeline
            pipe = pipeline('text-classification', model=test_model, device=-1)
            
            # Test inference
            result = pipe("This is a test sentence.")
            
            logger.info(f"Basic functionality test passed: {result}")
            return True
            
        except Exception as e:
            logger.error(f"Basic functionality test failed: {e}")
            return False
    
    def get_service_info(self) -> Dict[str, Any]:
        """Get service information"""
        return {
            'huggingface_available': HUGGINGFACE_AVAILABLE,
            'torch_available': torch.cuda.is_available() if HUGGINGFACE_AVAILABLE else False,
            'device': "cuda" if (HUGGINGFACE_AVAILABLE and torch.cuda.is_available()) else "cpu",
            'available_models': self.available_models,
            'worker_running': self.worker.isRunning() if self.worker else False
        }
    
    def shutdown(self):
        """Shutdown the service"""
        if self.worker:
            self.worker.stop()
            self.worker = None
        
        self.service_status.emit("shutdown", "HuggingFace service shutdown")
        logger.info("HuggingFace service shutdown completed")


def test_huggingface_installation():
    """Test HuggingFace installation"""
    print("Testing HuggingFace installation...")
    
    try:
        # Test imports
        from transformers import pipeline
        import torch
        
        print("✓ HuggingFace transformers imported successfully")
        print(f"✓ PyTorch version: {torch.__version__}")
        print(f"✓ CUDA available: {torch.cuda.is_available()}")
        
        # Test basic pipeline
        print("Testing basic pipeline...")
        pipe = pipeline('text-classification', model='distilbert-base-uncased-finetuned-sst-2-english')
        result = pipe("This is a positive sentence.")
        print(f"✓ Basic pipeline test passed: {result}")
        
        return True
        
    except Exception as e:
        print(f"✗ HuggingFace installation test failed: {e}")
        return False


if __name__ == "__main__":
    # Test HuggingFace installation
    success = test_huggingface_installation()
    if success:
        print("\n✓ HuggingFace installation verification completed successfully!")
    else:
        print("\n✗ HuggingFace installation verification failed!")
    
    exit(0 if success else 1)
