# AgentBrowser

Last updated: 2026-12-20

PySide6와 Qt WebEngine 기반의 데스크톱 브라우저에 QWebChannel 브리지와 HuggingFace Transformers 기반 로컬 모델 실행 기능을 붙인 실험적 프로젝트입니다.

## 주요 기능

- **브라우저 UI**: Qt WebEngine(Chromium) 기반 웹 뷰와 뒤로/앞으로/새로고침/URL 입력/Go/Home 툴바, 로딩 진행률 상태바 (`src/browser/main_window.py`, `src/browser/web_view.py`)
- **디버깅 환경**: 시작 시 JavaScript 콘솔 로그를 터미널로 출력하고, Chromium 원격 디버깅 포트 `9222` (`http://localhost:9222`)를 활성화 (`src/browser/main.py`)
- **Python ↔ JavaScript 브리지**: `QWebChannel`로 `pythonBridge` 객체를 등록하고 `window.AgentBridge`(`requestML`, `sendBrowserCommand` 등)를 주입 (`src/communication/bridge_refactored.py`, `src/communication/bridge.py`)
  - 지원 메시지 예: `connection_test`, `browser_command`(`navigate`, `reload`, `back`, `forward`), `ml_request`
- **HuggingFace 모델 서비스**: `transformers` pipeline을 워커 스레드에서 실행하는 `HuggingFaceService`와 모델 목록/캐시를 관리하는 `ModelLoader` (`src/ml/huggingface_service.py`, `src/ml/model_loader.py`)
  - 기본 등록 모델 예: `distilbert-base-uncased-finetuned-sst-2-english`(감정), `j-hartmann/emotion-english-distilroberta-base`(감정 분류), `unitary/toxic-bert`(독성 분류)
- **SmolLM3-3B 서비스**: `HuggingFaceTB/SmolLM3-3B` 모델을 CPU(float32) 모드로 로드해 텍스트 생성 (`src/ml/smollm3_service.py`). 브리지의 `MLRequestHandler`가 `smollm3` 관련 요청을 처리 (`src/communication/python_bridge.py`)
- **테스트 페이지**: 툴바의 `Test Bridge`/`HF Test` 버튼으로 `assets/test_page.html`, `assets/hf_test.html` 로드 (`assets/smollm3_test.html`도 포함)
- **로그 모니터**: `monitor_logs.py`가 브라우저 프로세스를 실행하고 로그를 `ALL`/`PYTHON`/`WEBENGINE`/`BRIDGE` 탭으로 분류해 표시 (`src/utils/log_monitor.py`)

## 요구사항

- Python 3.12+ (저장소에 별도 버전 고정 파일은 없음)
- `requirements.txt` 고정 패키지: `PySide6==6.9.1`, `PySide6-WebEngine==6.9.1`, `transformers==4.36.0`, `torch==2.1.0`, `tokenizers==0.15.0`, `numpy==1.24.3`, `sentencepiece==0.1.99`, `accelerate>=1.8.0`
- 모델 사용 시 HuggingFace에서 모델 파일을 내려받으므로 네트워크 접근이 필요하며, SmolLM3-3B는 CPU 모드로 로드됩니다.

## 설치 및 실행

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

cd src
python -m browser.main
```

- 브라우저와 로그 모니터를 함께 실행하려면 저장소 루트에서:

```bash
python monitor_logs.py
```

- Qt WebEngine 사용 가능 여부만 확인하려면:

```bash
python test_webengine.py
```

## 저장소 구조

```
.
├── assets/                  # 테스트용 HTML/JS (test_page.html, hf_test.html, smollm3_test.html, bridge_test.js)
├── plan/, plan copy/        # 설계/개발 계획 문서 (중복 사본 포함)
├── src/
│   ├── browser/             # main.py, main_window.py, web_view.py, enhanced_web_page.py
│   ├── communication/       # bridge.py, bridge_fixed.py, bridge_refactored.py, python_bridge.py, agent_bridge.js 등
│   ├── ml/                  # huggingface_service.py, model_loader.py, smollm3_service.py
│   └── utils/               # log_monitor.py
├── tests/                   # test_bridge_refactored.py
├── monitor_logs.py          # 브라우저 실행 + 로그 모니터
├── test_webengine.py        # Qt WebEngine 동작 확인 스크립트
├── requirements.txt
└── README.md
```

## 주의사항

- `src/browser/main.py`는 디버깅을 위해 `--disable-web-security`, `--allow-file-access-from-files`, 원격 디버깅 포트(`9222`)를 항상 설정합니다. 일반 용도로 사용할 때는 이 설정을 검토해야 합니다.
- `src/communication/`에는 브리지 구현이 여러 파일(`bridge.py`, `bridge_fixed.py`, `bridge_refactored.py`, `python_bridge.py`)로 병존합니다. 현재 `main_window.py`는 `bridge_refactored.BridgeManager`를 사용합니다.
- `src/utils/log_monitor.py`는 POSIX 전용 모듈(`termios`, `tty`)을 import하므로 Windows 환경에서는 로그 모니터 실행이 제한될 수 있습니다.
- HuggingFace 모델 로딩은 처음 실행 시 시간과 디스크/메모리를 많이 사용할 수 있습니다.
- 저장소에 라이선스 파일은 포함되어 있지 않습니다.
