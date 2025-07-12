#!/usr/bin/env python3
"""
AgentBrowser - Model Loader
Phase 3: HuggingFace model loading and management
"""

import os
import json
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, Signal, QTimer

logger = logging.getLogger(__name__)


class ModelLoader(QObject):
    """Model loading and management service"""
    
    # Signals
    model_list_updated = Signal(dict)  # model_info
    model_status_changed = Signal(str, str, str)  # model_name, status, message
    cache_updated = Signal(str, int)  # cache_type, size
    
    def __init__(self, cache_dir: str = None):
        super().__init__()
        
        # Setup cache directory
        if cache_dir is None:
            cache_dir = os.path.join(os.path.expanduser("~"), ".cache", "agentbrowser", "models")
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        # Model configurations
        self.available_models = {
            'sentiment_analysis': {
                'name': 'distilbert-base-uncased-finetuned-sst-2-english',
                'task': 'text-classification',
                'description': 'Sentiment analysis (positive/negative)',
                'size': '268MB',
                'supported_languages': ['en']
            },
            'emotion_detection': {
                'name': 'j-hartmann/emotion-english-distilroberta-base',
                'task': 'text-classification',
                'description': 'Emotion detection (joy, sadness, anger, fear, surprise, disgust)',
                'size': '308MB',
                'supported_languages': ['en']
            },
            'toxic_classification': {
                'name': 'unitary/toxic-bert',
                'task': 'text-classification',
                'description': 'Toxic comment classification',
                'size': '438MB',
                'supported_languages': ['en']
            },
            'question_answering': {
                'name': 'distilbert-base-cased-distilled-squad',
                'task': 'question-answering',
                'description': 'Question answering based on context',
                'size': '247MB',
                'supported_languages': ['en']
            },
            'text_generation': {
                'name': 'gpt2',
                'task': 'text-generation',
                'description': 'Text generation',
                'size': '548MB',
                'supported_languages': ['en']
            }
        }
        
        self.loaded_models = {}
        self.model_status = {}
        
        # Setup periodic cache cleanup
        self.cache_cleanup_timer = QTimer()
        self.cache_cleanup_timer.timeout.connect(self.cleanup_cache)
        self.cache_cleanup_timer.start(300000)  # 5 minutes
    
    def get_available_models(self) -> Dict[str, Dict[str, Any]]:
        """Get list of available models"""
        return self.available_models.copy()
    
    def get_model_info(self, model_key: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific model"""
        return self.available_models.get(model_key)
    
    def is_model_loaded(self, model_key: str) -> bool:
        """Check if a model is loaded"""
        return model_key in self.loaded_models
    
    def get_model_status(self, model_key: str) -> str:
        """Get model status"""
        return self.model_status.get(model_key, 'not_loaded')
    
    def update_model_status(self, model_key: str, status: str, message: str = ''):
        """Update model status"""
        self.model_status[model_key] = status
        self.model_status_changed.emit(model_key, status, message)
        logger.info(f"Model {model_key} status: {status} - {message}")
    
    def register_loaded_model(self, model_key: str, model_pipeline):
        """Register a loaded model"""
        self.loaded_models[model_key] = {
            'pipeline': model_pipeline,
            'loaded_time': datetime.now().isoformat(),
            'usage_count': 0
        }
        self.update_model_status(model_key, 'loaded', 'Model successfully loaded')
    
    def get_loaded_model(self, model_key: str):
        """Get a loaded model pipeline"""
        if model_key in self.loaded_models:
            self.loaded_models[model_key]['usage_count'] += 1
            return self.loaded_models[model_key]['pipeline']
        return None
    
    def unload_model(self, model_key: str):
        """Unload a model from memory"""
        if model_key in self.loaded_models:
            del self.loaded_models[model_key]
            self.update_model_status(model_key, 'unloaded', 'Model unloaded from memory')
    
    def get_cache_info(self) -> Dict[str, Any]:
        """Get cache information"""
        cache_info = {
            'cache_dir': str(self.cache_dir),
            'total_size': 0,
            'file_count': 0,
            'models': []
        }
        
        try:
            for item in self.cache_dir.rglob('*'):
                if item.is_file():
                    cache_info['file_count'] += 1
                    cache_info['total_size'] += item.stat().st_size
            
            # Convert bytes to MB
            cache_info['total_size_mb'] = round(cache_info['total_size'] / (1024 * 1024), 2)
            
        except Exception as e:
            logger.error(f"Error getting cache info: {e}")
        
        return cache_info
    
    def cleanup_cache(self):
        """Clean up old cache files"""
        try:
            cache_info = self.get_cache_info()
            
            # If cache is too large (> 2GB), clean up
            if cache_info['total_size'] > 2 * 1024 * 1024 * 1024:  # 2GB
                logger.info("Cache size exceeded 2GB, cleaning up...")
                # Implementation for cache cleanup would go here
                # For now, just emit signal
                self.cache_updated.emit('cleanup', cache_info['file_count'])
        
        except Exception as e:
            logger.error(f"Error during cache cleanup: {e}")
    
    def get_system_info(self) -> Dict[str, Any]:
        """Get system information for model loading"""
        import psutil
        
        try:
            # Get memory info
            memory = psutil.virtual_memory()
            
            # Get disk space
            disk = psutil.disk_usage('/')
            
            system_info = {
                'memory': {
                    'total_gb': round(memory.total / (1024**3), 2),
                    'available_gb': round(memory.available / (1024**3), 2),
                    'used_percent': memory.percent
                },
                'disk': {
                    'total_gb': round(disk.total / (1024**3), 2),
                    'free_gb': round(disk.free / (1024**3), 2),
                    'used_percent': round((disk.used / disk.total) * 100, 2)
                },
                'cache': self.get_cache_info()
            }
            
            return system_info
            
        except ImportError:
            logger.warning("psutil not available, returning basic info")
            return {
                'memory': {'total_gb': 'unknown', 'available_gb': 'unknown', 'used_percent': 'unknown'},
                'disk': {'total_gb': 'unknown', 'free_gb': 'unknown', 'used_percent': 'unknown'},
                'cache': self.get_cache_info()
            }
        except Exception as e:
            logger.error(f"Error getting system info: {e}")
            return {'error': str(e)}
    
    def validate_model_requirements(self, model_key: str) -> Dict[str, Any]:
        """Validate if system meets model requirements"""
        model_info = self.get_model_info(model_key)
        if not model_info:
            return {'valid': False, 'error': 'Model not found'}
        
        system_info = self.get_system_info()
        
        validation_result = {
            'valid': True,
            'warnings': [],
            'errors': [],
            'model_info': model_info,
            'system_info': system_info
        }
        
        # Check memory requirements (rough estimate)
        if isinstance(system_info.get('memory', {}).get('available_gb'), (int, float)):
            available_memory = system_info['memory']['available_gb']
            if available_memory < 2:  # Less than 2GB available
                validation_result['warnings'].append(
                    f"Low memory available ({available_memory}GB). Model may load slowly."
                )
        
        # Check disk space
        if isinstance(system_info.get('disk', {}).get('free_gb'), (int, float)):
            free_disk = system_info['disk']['free_gb']
            if free_disk < 1:  # Less than 1GB free
                validation_result['errors'].append(
                    f"Insufficient disk space ({free_disk}GB free). Need at least 1GB."
                )
                validation_result['valid'] = False
        
        return validation_result
    
    def export_model_config(self, filename: str = None) -> str:
        """Export model configuration to JSON"""
        if filename is None:
            filename = f"model_config_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        config_data = {
            'available_models': self.available_models,
            'loaded_models': {k: {
                'loaded_time': v['loaded_time'],
                'usage_count': v['usage_count']
            } for k, v in self.loaded_models.items()},
            'model_status': self.model_status,
            'cache_info': self.get_cache_info(),
            'system_info': self.get_system_info(),
            'export_time': datetime.now().isoformat()
        }
        
        config_path = self.cache_dir / filename
        try:
            with open(config_path, 'w') as f:
                json.dump(config_data, f, indent=2)
            
            logger.info(f"Model configuration exported to: {config_path}")
            return str(config_path)
            
        except Exception as e:
            logger.error(f"Error exporting model config: {e}")
            raise
    
    def get_model_statistics(self) -> Dict[str, Any]:
        """Get model usage statistics"""
        stats = {
            'total_available': len(self.available_models),
            'total_loaded': len(self.loaded_models),
            'usage_stats': {},
            'status_summary': {}
        }
        
        # Usage statistics
        for model_key, model_data in self.loaded_models.items():
            stats['usage_stats'][model_key] = {
                'usage_count': model_data['usage_count'],
                'loaded_time': model_data['loaded_time']
            }
        
        # Status summary
        for status in self.model_status.values():
            stats['status_summary'][status] = stats['status_summary'].get(status, 0) + 1
        
        return stats
