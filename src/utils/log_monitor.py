#!/usr/bin/env python3
"""
AgentBrowser - Enhanced Terminal Log Monitor
실시간 로그 모니터링 도구 with 개선된 가독성 및 로그 분류
"""

import sys
import os
import threading
import time
import queue
import re
from datetime import datetime
from collections import deque
import select
import termios
import tty
import logging

class LogMonitor:
    """개선된 터미널 로그 모니터링 도구"""
    
    def __init__(self, max_lines=1000):
        self.max_lines = max_lines
        self.current_tab = 0  # 0: All, 1: Python, 2: WebEngine, 3: Bridge
        self.tabs = ["ALL", "PYTHON", "WEBENGINE", "BRIDGE"]
        self.tab_colors = ["\033[97m", "\033[93m", "\033[94m", "\033[92m"]  # White, Yellow, Blue, Green
        
        # 로그 저장소
        self.all_logs = deque(maxlen=max_lines)
        self.python_logs = deque(maxlen=max_lines)
        self.webengine_logs = deque(maxlen=max_lines)
        self.bridge_logs = deque(maxlen=max_lines)
        
        # 로그 통계
        self.log_counts = {"ALL": 0, "PYTHON": 0, "WEBENGINE": 0, "BRIDGE": 0}
        
        # 스레드 제어
        self.running = True
        self.log_queue = queue.Queue()
        
        # 터미널 설정
        self.original_settings = None
        
        # 로그 패턴 매칭
        self.log_patterns = {
            'python': re.compile(r'(🐍|PY-|python|Python|INFO:|DEBUG:|WARNING:|ERROR:|CRITICAL:)'),
            'webengine': re.compile(r'(🌐|JS-|WEBENGINE|WebEngine|console\.|qt\.webengine|chromium)'),
            'bridge': re.compile(r'(🔗|BRIDGE|QWebChannel|pythonBridge|AgentBridge|bridge)')
        }
        
    def setup_terminal(self):
        """터미널 설정 초기화"""
        if os.name == 'posix':
            self.original_settings = termios.tcgetattr(sys.stdin)
            tty.setraw(sys.stdin.fileno())
        
        # 화면 클리어 및 커서 숨기기
        print("\033[2J\033[H\033[?25l", end="", flush=True)
        
    def restore_terminal(self):
        """터미널 설정 복원"""
        if self.original_settings and os.name == 'posix':
            termios.tcsetattr(sys.stdin, termios.TCSADRAIN, self.original_settings)
        
        # 커서 보이기
        print("\033[?25h", end="", flush=True)
        
    def add_log(self, message, log_type="INFO"):
        """개선된 로그 추가 및 분류"""
        timestamp = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        
        # 메시지 내용 기반 자동 분류
        category = self._categorize_message(message, log_type)
        
        # 카테고리별 이모지, 색상, 레이블
        category_info = {
            "PYTHON": {"emoji": "🐍", "color": "\033[93m", "label": "PY"},
            "WEBENGINE": {"emoji": "🌐", "color": "\033[94m", "label": "WE"},
            "BRIDGE": {"emoji": "🔗", "color": "\033[92m", "label": "BR"},
            "GENERAL": {"emoji": "📝", "color": "\033[97m", "label": "GN"}
        }
        
        info = category_info.get(category, category_info["GENERAL"])
        
        # 메시지 포맷팅 (가독성 개선)
        clean_message = self._clean_message(message)
        formatted_log = self._format_log_entry(
            timestamp, info["emoji"], info["color"], info["label"], 
            log_type, clean_message
        )
        
        # 로그 저장 및 통계 업데이트
        self._store_log(formatted_log, category)
        self.log_queue.put(("refresh", None))
    
    def _categorize_message(self, message, log_type):
        """메시지 내용을 기반으로 카테고리 자동 분류"""
        message_lower = message.lower()
        
        # Bridge 관련 키워드 우선 체크
        if self.log_patterns['bridge'].search(message) or 'bridge' in log_type.lower():
            return "BRIDGE"
        
        # WebEngine 관련 키워드 체크
        if (self.log_patterns['webengine'].search(message) or 
            'webengine' in log_type.lower() or 'js-' in log_type.lower()):
            return "WEBENGINE"
        
        # Python 관련 키워드 체크
        if (self.log_patterns['python'].search(message) or 
            'py-' in log_type.lower() or any(level in message_lower for level in ['info:', 'debug:', 'warning:', 'error:', 'critical:'])):
            return "PYTHON"
        
        return "GENERAL"
    
    def _clean_message(self, message):
        """메시지 정리 및 가독성 개선"""
        # ANSI 색상 코드 제거
        ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
        clean_msg = ansi_escape.sub('', message)
        
        # 불필요한 공백 정리
        clean_msg = ' '.join(clean_msg.split())
        
        # 너무 긴 메시지 줄바꿈
        if len(clean_msg) > 80:
            clean_msg = clean_msg[:77] + "..."
        
        return clean_msg
    
    def _format_log_entry(self, timestamp, emoji, color, label, log_type, message):
        """로그 엔트리 포맷팅"""
        # 컴팩트한 포맷으로 가독성 향상
        return f"{color}{emoji} [{timestamp}] {label}-{log_type}: {message}\033[0m"
    
    def _store_log(self, formatted_log, category):
        """로그 저장 및 통계 업데이트"""
        # 모든 로그에 추가
        self.all_logs.append(formatted_log)
        self.log_counts["ALL"] += 1
        
        # 카테고리별 로그에 추가
        if category == "PYTHON":
            self.python_logs.append(formatted_log)
            self.log_counts["PYTHON"] += 1
        elif category == "WEBENGINE":
            self.webengine_logs.append(formatted_log)
            self.log_counts["WEBENGINE"] += 1
        elif category == "BRIDGE":
            self.bridge_logs.append(formatted_log)
            self.log_counts["BRIDGE"] += 1
        
    def get_current_logs(self):
        """현재 탭의 로그 반환"""
        if self.current_tab == 0:
            return list(self.all_logs)
        elif self.current_tab == 1:
            return list(self.python_logs)
        elif self.current_tab == 2:
            return list(self.webengine_logs)
        elif self.current_tab == 3:
            return list(self.bridge_logs)
        return []
        
    def draw_header(self):
        """개선된 헤더 그리기"""
        print("\033[H", end="")  # 커서를 맨 위로
        
        # 제목
        title = "🔍 AgentBrowser Enhanced Log Monitor"
        print(f"\033[1;97m{title.center(80)}\033[0m")
        print("=" * 80)
        
        # 탭 메뉴 with 통계
        tab_line = ""
        for i, tab in enumerate(self.tabs):
            count = self.log_counts[tab]
            if i == self.current_tab:
                tab_line += f"\033[1;{self.tab_colors[i][2:]}m[{tab}({count})]\033[0m "
            else:
                tab_line += f"\033[2m {tab}({count}) \033[0m "
        
        print(f"Tabs: {tab_line}")
        
        # 현재 탭 정보
        current_tab_name = self.tabs[self.current_tab]
        current_count = len(self.get_current_logs())
        print(f"\033[1mCurrent: {current_tab_name} ({current_count} logs)\033[0m")
        
        print(f"\033[2mControls: [1-4] Switch Tab | [Q] Quit | [C] Clear | [R] Refresh\033[0m")
        print("-" * 80)
        
    def draw_logs(self):
        """개선된 로그 그리기"""
        logs = self.get_current_logs()
        
        # 터미널 크기 가져오기
        try:
            rows, cols = os.popen('stty size', 'r').read().split()
            terminal_height = int(rows) - 8  # 헤더 및 푸터 공간 제외
            terminal_width = int(cols)
        except:
            terminal_height = 20
            terminal_width = 80
            
        # 로그가 없는 경우
        if not logs:
            empty_msg = f"No {self.tabs[self.current_tab]} logs available"
            print(f"\033[2m{empty_msg.center(terminal_width)}\033[0m")
            return
            
        # 최근 로그부터 표시
        recent_logs = logs[-terminal_height:] if len(logs) > terminal_height else logs
        
        for i, log in enumerate(recent_logs):
            # 줄 번호 추가 (선택적)
            line_num = len(logs) - len(recent_logs) + i + 1
            print(f"\033[2m{line_num:3d}\033[0m │ {log}")
            
        # 로그가 잘린 경우 표시
        if len(logs) > terminal_height:
            truncated_count = len(logs) - terminal_height
            print(f"\033[2m... ({truncated_count} more logs hidden)\033[0m")
            
    def refresh_display(self):
        """개선된 화면 새로고침"""
        print("\033[2J", end="")  # 화면 클리어
        self.draw_header()
        self.draw_logs()
        
        # 푸터 정보
        current_tab = self.tabs[self.current_tab]
        current_count = len(self.get_current_logs())
        total_count = self.log_counts["ALL"]
        
        footer = f"Tab: {current_tab} | Showing: {current_count} | Total: {total_count} | Time: {datetime.now().strftime('%H:%M:%S')}"
        print(f"\n\033[2m{footer}\033[0m", end="", flush=True)
        
    def handle_input(self):
        """개선된 키보드 입력 처리"""
        while self.running:
            if os.name == 'posix':
                if select.select([sys.stdin], [], [], 0.1)[0]:
                    char = sys.stdin.read(1)
                    
                    if char.lower() == 'q':
                        self.running = False
                        break
                    elif char in '1234':
                        new_tab = int(char) - 1
                        if new_tab != self.current_tab:
                            self.current_tab = new_tab
                            self.log_queue.put(("refresh", None))
                    elif char.lower() == 'c':
                        self.clear_current_logs()
                        self.log_queue.put(("refresh", None))
                    elif char.lower() == 'r':
                        self.log_queue.put(("refresh", None))
                    elif char == ' ':  # 스페이스바로 일시정지/재개
                        self.log_queue.put(("refresh", None))
            else:
                time.sleep(0.1)
                
    def clear_current_logs(self):
        """현재 탭의 로그 클리어 (통계 포함)"""
        if self.current_tab == 0:
            self.all_logs.clear()
            self.python_logs.clear()
            self.webengine_logs.clear()
            self.bridge_logs.clear()
            # 모든 통계 리셋
            for key in self.log_counts:
                self.log_counts[key] = 0
        elif self.current_tab == 1:
            self.python_logs.clear()
            self.log_counts["PYTHON"] = 0
        elif self.current_tab == 2:
            self.webengine_logs.clear()
            self.log_counts["WEBENGINE"] = 0
        elif self.current_tab == 3:
            self.bridge_logs.clear()
            self.log_counts["BRIDGE"] = 0
            
    def run(self):
        """모니터 실행"""
        try:
            self.setup_terminal()
            
            # 입력 처리 스레드 시작
            input_thread = threading.Thread(target=self.handle_input, daemon=True)
            input_thread.start()
            
            # 초기 화면 그리기
            self.refresh_display()
            
            # 메인 루프
            while self.running:
                try:
                    event, data = self.log_queue.get(timeout=0.5)
                    if event == "refresh":
                        self.refresh_display()
                except queue.Empty:
                    continue
                    
        except KeyboardInterrupt:
            self.running = False
        finally:
            self.restore_terminal()
            print("\n\n로그 모니터를 종료합니다.")


# 전역 로그 모니터 인스턴스
log_monitor = None

def init_log_monitor():
    """로그 모니터 초기화"""
    global log_monitor
    if log_monitor is None:
        log_monitor = LogMonitor()
    return log_monitor

def add_log_to_monitor(message, log_type="INFO"):
    """로그 모니터에 로그 추가"""
    global log_monitor
    if log_monitor:
        log_monitor.add_log(message, log_type)

def start_log_monitor():
    """로그 모니터 시작"""
    global log_monitor
    if log_monitor:
        log_monitor.run()


if __name__ == "__main__":
    # 테스트 실행
    monitor = LogMonitor()
    
    # 테스트 로그 추가
    monitor.add_log("Python application started", "PY-INFO")
    monitor.add_log("WebEngine initialized", "WEBENGINE-INFO")
    monitor.add_log("Bridge connection established", "BRIDGE-INFO")
    monitor.add_log("JavaScript console message", "JS-LOG")
    
    # 모니터 실행
    monitor.run()
