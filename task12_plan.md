# TASK 12 — EXE 패키징 상세 계획서

---

## 1. 목표

PyInstaller를 사용해 윈도우에서 더블클릭으로 실행 가능한
단일 EXE 파일을 생성한다.

---

## 2. 패키징 전 체크리스트

- [ ] `DEBUG_MODE = False` 확인
- [ ] 모든 테스트 통과 확인
- [ ] `assets/sprites/` 이미지 파일 전부 있는지 확인
- [ ] `save/`, `logs/` 폴더 존재 확인
- [ ] `requirements.txt` 최신화 확인

---

## 3. PyInstaller 설치 및 기본 빌드

```bash
# 설치
pip install pyinstaller

# 기본 테스트 빌드
pyinstaller --onefile main.py
```

---

## 4. EXE 경로 처리 (핵심)

PyInstaller로 --onefile 빌드 시 리소스 파일 경로가 달라진다.
모든 파일 경로를 아래 함수를 통해 처리해야 한다.

```python
# main.py 또는 config.py 에 추가

import sys
import os

def resource_path(relative_path: str) -> str:
    """
    개발 환경과 PyInstaller EXE 환경 모두에서
    올바른 파일 경로를 반환한다.
    """
    if hasattr(sys, '_MEIPASS'):
        # PyInstaller 임시 압축 해제 폴더
        base_path = sys._MEIPASS
    else:
        # 개발 환경
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)
```

### 사용 예시
```python
# 이미지 로드
img_path = resource_path("assets/sprites/1메무.png")
img = Image.open(img_path)

# 저장 파일 (EXE와 같은 폴더에 생성)
save_path = os.path.join(os.path.dirname(sys.executable), "save", "save.json")

# 로그 폴더 (EXE와 같은 폴더에 생성)
log_dir = os.path.join(os.path.dirname(sys.executable), "logs")
```

> **주의:** assets(읽기 전용)는 _MEIPASS 기준
> save, logs(읽기/쓰기)는 sys.executable 기준으로 분리

---

## 5. .spec 파일 작성

PyInstaller spec 파일로 assets 폴더를 포함시킨다.

```python
# tamagotchi.spec

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('assets', 'assets'),   # assets 폴더 전체 포함
    ],
    hiddenimports=['PIL._tkinter_finder'],
    ...
)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='픽셀다마고치',
    debug=False,
    strip=False,
    upx=True,
    console=False,       # 콘솔 창 숨김
    icon='assets/icon.ico',
)
```

### spec 빌드 명령
```bash
pyinstaller tamagotchi.spec
```

---

## 6. 아이콘 파일 (.ico) 제작

```
requirements:
  - 256×256px PNG → .ico 변환
  - 캐릭터 이미지 중 하나 활용

변환 방법 (Pillow):
  from PIL import Image
  img = Image.open("assets/sprites/1메무.png")
  img.save("assets/icon.ico", format="ICO", sizes=[(256,256),(128,128),(64,64),(32,32),(16,16)])
```

---

## 7. 빌드 명령 순서

```bash
# 1. 아이콘 생성
python make_icon.py

# 2. spec 파일로 빌드
pyinstaller tamagotchi.spec

# 3. 결과물 확인
dist/픽셀다마고치.exe
```

---

## 8. 배포 폴더 구성

```
배포/
├── 픽셀다마고치.exe    ← 실행 파일
├── save/               ← 자동 생성 (최초 실행 시)
└── logs/               ← 자동 생성 (이벤트 발생 시)
```

> save, logs 폴더는 EXE 실행 시 없으면 자동 생성되도록 코드 처리

---

## 9. EXE 실행 전 자동 폴더 생성 코드

```python
# main.py 시작 부분에 추가

import os, sys

def init_directories():
    """EXE 실행 환경에서 필요한 폴더 자동 생성"""
    if hasattr(sys, '_MEIPASS'):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.abspath(".")

    os.makedirs(os.path.join(base, "save"), exist_ok=True)
    os.makedirs(os.path.join(base, "logs"), exist_ok=True)

init_directories()
```

---

## 10. 최종 윈도우 테스트 항목

- [ ] EXE 더블클릭 실행 확인
- [ ] 콘솔 창 표시 안 됨 확인
- [ ] 아이콘 정상 표시 확인
- [ ] 이미지 전체 정상 로드 확인
- [ ] save / logs 폴더 자동 생성 확인
- [ ] 저장 / 불러오기 EXE 환경에서 정상 동작
- [ ] 로그 PNG 생성 경로 정상 확인
- [ ] 다른 PC에서 실행 테스트 (의존성 없이 동작)

---

## 11. 작업 순서

1. `resource_path()` 함수 전체 코드에 적용
2. save / logs 경로를 sys.executable 기준으로 수정
3. `make_icon.py` 작성 및 아이콘 생성
4. `tamagotchi.spec` 파일 작성
5. PyInstaller 빌드 실행
6. dist 폴더에서 EXE 실행 테스트
7. 배포 폴더 정리
8. 다른 PC 이전 테스트

---

## 12. 완료 기준

- [ ] `픽셀다마고치.exe` 단일 파일 생성 완료
- [ ] 더블클릭 실행 정상 동작 (콘솔 창 없음)
- [ ] 이미지 / 저장 / 로그 전체 기능 EXE 환경에서 정상 동작
- [ ] 배포 폴더 구성 완료 (EXE + save + logs)
- [ ] 다른 PC 테스트 통과
