#!/usr/bin/env python3
"""
AgentBrowser - Standalone Log Monitor
터미널에서 실행하는 독립적인 로그 모니터링 도구
"""

import sys
import os
import threading
import time
import subprocess
import signal
from datetime import datetime

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from utils.log_monitor import LogMonitor

class AgentBrowserLogMonitor:
    """AgentBrowser 전용 로그 모니터"""
    
    def __init__(self):
        self.monitor = LogMonitor()
        self.browser_process = None
        self.running = True
        
    def start_browser(self):
        """브라우저 프로세스 시작"""
        try:
            print("🚀 Starting AgentBrowser...")
            
            # Change to src directory and start browser
            env = os.environ.copy()
            env['PYTHONPATH'] = os.path.join(os.path.dirname(__file__), 'src')
            
            self.browser_process = subprocess.Popen(
                [sys.executable, '-m', 'browser.main'],
                cwd=os.path.join(os.path.dirname(__file__), 'src'),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                universal_newlines=True,
                bufsize=1,
                env=env
            )
            
            # Start log capture thread
            log_thread = threading.Thread(target=self.capture_logs, daemon=True)
            log_thread.start()
            
            return True
            
        except Exception as e:
            print(f"❌ Failed to start browser: {e}")
            return False
    
    def capture_logs(self):
        """브라우저 프로세스의 로그 캡처"""
        if not self.browser_process:
            return
            
        try:
            for line in iter(self.browser_process.stdout.readline, ''):
                if not line:
                    break
                    
                line = line.strip()
                if line:
                    # Parse log type from the line
                    if '🐍' in line or 'PY-' in line:
                        log_type = "PY-INFO"
                    elif '🌐' in line or 'JS-' in line or 'WEBENGINE' in line:
                        log_type = "WEBENGINE-INFO"
                    elif '🔗' in line or 'BRIDGE' in line:
                        log_type = "BRIDGE-INFO"
                    else:
                        log_type = "GENERAL"
                    
                    # Add to monitor
                    self.monitor.add_log(line, log_type)
                    
        except Exception as e:
            self.monitor.add_log(f"Log capture error: {e}", "ERROR")
    
    def stop_browser(self):
        """브라우저 프로세스 종료"""
        if self.browser_process:
            try:
                self.browser_process.terminate()
                self.browser_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.browser_process.kill()
            except Exception as e:
                print(f"Error stopping browser: {e}")
    
    def run(self):
        """모니터 실행"""
        try:
            # Setup signal handlers
            signal.signal(signal.SIGINT, self.signal_handler)
            signal.signal(signal.SIGTERM, self.signal_handler)
            
            print("=" * 60)
            print("🔍 AgentBrowser Log Monitor")
            print("=" * 60)
            print("Controls:")
            print("  [1-4] Switch tabs (ALL/PYTHON/WEBENGINE/BRIDGE)")
            print("  [C] Clear current tab logs")
            print("  [Q] Quit")
            print("=" * 60)
            
            # Start browser
            if not self.start_browser():
                return
            
            # Add initial logs
            self.monitor.add_log("AgentBrowser Log Monitor started", "MONITOR-INFO")
            self.monitor.add_log("Browser process launched", "MONITOR-INFO")
            
            # Run monitor
            self.monitor.run()
            
        except KeyboardInterrupt:
            pass
        finally:
            self.cleanup()
    
    def signal_handler(self, signum, frame):
        """시그널 핸들러"""
        self.running = False
        self.cleanup()
        sys.exit(0)
    
    def cleanup(self):
        """정리 작업"""
        print("\n🛑 Shutting down...")
        self.stop_browser()
        print("✅ Cleanup complete")


if __name__ == "__main__":
    monitor = AgentBrowserLogMonitor()
    monitor.run()
