# AgentBrowser

## 1. 프로젝트 개요

AgentBrowser는 Python, PySide6, 그리고 HuggingFace Transformers를 기반으로 하는 고급 기능을 갖춘 웹 브라우저입니다. 이 프로젝트의 핵심 목표는 최신 웹 기술과 머신러닝을 통합하여, 단순한 웹 브라우징을 넘어 지능형 에이전트로서의 기능을 수행하는 것입니다.

## 2. 핵심 기능

- **Chromium 기반 웹 브라우징**: Qt WebEngine을 사용하여 안정적이고 빠른 웹 브라우징 경험을 제공합니다.
- **Python ↔ JavaScript 실시간 통신**: `QWebChannel`을 통해 브라우저의 프론트엔드(JavaScript)와 백엔드(Python) 간의 원활한 양방향 통신을 지원합니다.
- **HuggingFace ML 모델 통합**: 브라우저 내에 HuggingFace의 강력한 자연어 처리(NLP) 모델을 내장하여, 웹 콘텐츠 분석, 질의응답, 텍스트 생성 등 다양한 AI 기능을 제공합니다.
- **모듈식 아키텍처**: 각 기능(브라우저, 통신, ML)이 독립된 모듈로 설계되어 유지보수와 확장이 용이합니다.

## 3. 기술 스택

- **언어**: Python 3.12
- **GUI 프레임워크**: PySide6
- **웹 엔진**: Qt WebEngine (Chromium 기반)
- **통신**: QWebChannel
- **머신러닝**: HuggingFace Transformers, PyTorch

## 4. 설치 및 실행

**요구사항**: Python 3.12+, `venv` 또는 `conda`

1.  **가상 환경 생성 및 활성화**:
    ```bash
    python -m venv venv
    source venv/bin/activate
    ```

2.  **의존성 설치**:
    ```bash
    pip install -r requirements.txt
    ```

3.  **애플리케이션 실행**:
    ```bash
    cd src
    python -m browser.main
    ```
    ```bash
    python monitor_logs.py
    ```

## 5. 프로젝트 구조

```
/home/siusiu/AgentBrower
├── assets/             # HTML, JS, CSS 등 정적 파일
├── src/
│   ├── browser/        # 브라우저 핵심 로직 (main.py, main_window.py)
│   ├── communication/  # Python-JS 통신 브릿지 (bridge.py)
│   └── ml/             # 머신러닝 서비스 (huggingface_service.py)
├── requirements.txt    # Python 의존성 목록
└── README.md           # 프로젝트 소개
```
