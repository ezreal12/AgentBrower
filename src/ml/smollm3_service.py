#!/usr/bin/env python3
"""
AgentBrowser - SmolLM3-3B Service
CPU 모드로 SmolLM3-3B 모델을 로드하고 추론을 수행하는 서비스
"""

import logging
import time
import json
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from typing import Dict, Any, Optional, List
import threading
import queue

logger = logging.getLogger(__name__)

class SmolLM3Service:
    """SmolLM3-3B 모델 서비스 (CPU 모드)"""
    
    def __init__(self):
        self.model_name = "HuggingFaceTB/SmolLM3-3B"
        self.device = "cpu"  # CPU 모드 강제
        self.model = None
        self.tokenizer = None
        self.is_loaded = False
        self.loading_lock = threading.Lock()
        
        # 추론 파라미터 (권장값)
        self.generation_config = {
            "temperature": 0.6,
            "top_p": 0.95,
            "max_new_tokens": 1024,  # 초기에는 작게 설정
            "do_sample": True,
            "pad_token_id": None,  # 토크나이저 로드 후 설정
        }
        
        logger.info(f"SmolLM3Service initialized - Model: {self.model_name}, Device: {self.device}")
    
    def load_model(self) -> Dict[str, Any]:
        """모델과 토크나이저를 CPU 모드로 로드"""
        with self.loading_lock:
            if self.is_loaded:
                return {
                    "success": True,
                    "message": "Model already loaded",
                    "device": self.device,
                    "model_name": self.model_name
                }
            
            try:
                start_time = time.time()
                logger.info(f"🤖 Loading SmolLM3-3B model on {self.device}...")
                
                # 토크나이저 로드
                logger.info("Loading tokenizer...")
                self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                
                # 패딩 토큰 설정
                if self.tokenizer.pad_token is None:
                    self.tokenizer.pad_token = self.tokenizer.eos_token
                
                self.generation_config["pad_token_id"] = self.tokenizer.pad_token_id
                
                # 모델 로드 (CPU 모드, device_map 없이)
                logger.info("Loading model...")
                self.model = AutoModelForCausalLM.from_pretrained(
                    self.model_name,
                    torch_dtype=torch.float32,  # CPU에서는 float32 사용
                    trust_remote_code=True,
                    low_cpu_mem_usage=True  # 메모리 효율적 로딩
                )
                
                # 모델을 CPU로 이동
                logger.info(f"Moving model to {self.device}...")
                self.model = self.model.to(self.device)
                self.model.eval()  # 추론 모드로 설정
                
                load_time = time.time() - start_time
                self.is_loaded = True
                
                logger.info(f"✅ SmolLM3-3B model loaded successfully in {load_time:.2f}s")
                
                return {
                    "success": True,
                    "message": f"Model loaded successfully in {load_time:.2f}s",
                    "device": self.device,
                    "model_name": self.model_name,
                    "load_time": load_time,
                    "vocab_size": self.tokenizer.vocab_size,
                    "model_params": sum(p.numel() for p in self.model.parameters()),
                }
                
            except Exception as e:
                logger.error(f"❌ Error loading SmolLM3-3B model: {e}")
                self.is_loaded = False
                return {
                    "success": False,
                    "error": str(e),
                    "message": f"Failed to load model: {e}"
                }
    
    def unload_model(self) -> Dict[str, Any]:
        """모델 언로드"""
        with self.loading_lock:
            try:
                if self.model is not None:
                    del self.model
                    self.model = None
                
                if self.tokenizer is not None:
                    del self.tokenizer
                    self.tokenizer = None
                
                # GPU 메모리 정리 (CPU 모드에서는 불필요하지만 일관성을 위해)
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                
                self.is_loaded = False
                logger.info("✅ SmolLM3-3B model unloaded successfully")
                
                return {
                    "success": True,
                    "message": "Model unloaded successfully"
                }
                
            except Exception as e:
                logger.error(f"❌ Error unloading model: {e}")
                return {
                    "success": False,
                    "error": str(e),
                    "message": f"Failed to unload model: {e}"
                }
    
    def generate_text(self, prompt: str, max_new_tokens: int = None, **kwargs) -> Dict[str, Any]:
        """텍스트 생성"""
        if not self.is_loaded:
            return {
                "success": False,
                "error": "Model not loaded",
                "message": "Please load the model first"
            }
        
        try:
            start_time = time.time()
            
            # 채팅 템플릿 적용
            messages = [{"role": "user", "content": prompt}]
            text = self.tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True
            )
            
            # 토크나이즈
            model_inputs = self.tokenizer([text], return_tensors="pt").to(self.device)
            
            # 생성 파라미터 설정
            generation_params = self.generation_config.copy()
            if max_new_tokens is not None:
                generation_params["max_new_tokens"] = max_new_tokens
            
            # 추가 파라미터 적용
            generation_params.update(kwargs)
            
            logger.info(f"🤖 Generating text with params: {generation_params}")
            
            # 텍스트 생성
            with torch.no_grad():
                generated_ids = self.model.generate(
                    **model_inputs,
                    **generation_params
                )
            
            # 출력 디코딩
            output_ids = generated_ids[0][len(model_inputs.input_ids[0]):]
            generated_text = self.tokenizer.decode(output_ids, skip_special_tokens=True)
            
            generation_time = time.time() - start_time
            
            logger.info(f"✅ Text generated in {generation_time:.2f}s")
            
            return {
                "success": True,
                "generated_text": generated_text,
                "prompt": prompt,
                "generation_time": generation_time,
                "input_tokens": len(model_inputs.input_ids[0]),
                "output_tokens": len(output_ids),
                "total_tokens": len(generated_ids[0])
            }
            
        except Exception as e:
            logger.error(f"❌ Error generating text: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": f"Failed to generate text: {e}"
            }
    
    def test_model(self) -> Dict[str, Any]:
        """모델 테스트"""
        if not self.is_loaded:
            return {
                "success": False,
                "error": "Model not loaded",
                "message": "Please load the model first"
            }
        
        test_prompt = "Give me a brief explanation of gravity in simple terms."
        logger.info(f"🧪 Testing model with prompt: {test_prompt}")
        
        result = self.generate_text(test_prompt, max_new_tokens=100)
        
        if result["success"]:
            logger.info(f"✅ Model test successful: {result['generated_text'][:100]}...")
        else:
            logger.error(f"❌ Model test failed: {result.get('error', 'Unknown error')}")
        
        return result
    
    def get_status(self) -> Dict[str, Any]:
        """서비스 상태 반환"""
        return {
            "model_name": self.model_name,
            "device": self.device,
            "is_loaded": self.is_loaded,
            "model_available": self.model is not None,
            "tokenizer_available": self.tokenizer is not None,
            "generation_config": self.generation_config
        }

# 전역 서비스 인스턴스
smollm3_service = SmolLM3Service()

def get_smollm3_service() -> SmolLM3Service:
    """SmolLM3 서비스 인스턴스 반환"""
    return smollm3_service
