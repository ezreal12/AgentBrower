---
trigger: always_on
---

##  **개발 전략 핵심**

### **점진적 개발 (Incremental Development)**
- 각 Phase는 독립적으로 테스트 가능
- 이전 단계 완료 없이도 다음 단계 병렬 개발 가능
- 매 단계마다 실행 가능한 데모 제공

### **기술 복잡도 순차 적용**
```
Phase 1: PySide6 + Qt WebEngine (기본 브라우저)
Phase 2: QWebChannel (Python ↔ JavaScript 통신)  
Phase 3: HuggingFace 설치 및 기본 실행 테스트
Phase 4: HuggingFace (고급 ML)
Phase 5: Nuitka (패키징 + 최적화)
```

## **개발 규칙**
### 모든 파일은 소스코드 300라인 이내로 작성
### 300라인을 초과하는 파일은 작은 파일로 나누어서 작성