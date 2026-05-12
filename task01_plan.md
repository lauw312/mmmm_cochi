# TASK 01 — 프로젝트 세팅 및 기본 구조 상세 계획서

---

## 1. 목표

개발 시작 전 환경 구성과 전체 코드 뼈대를 잡아두는 단계.  
이후 모든 태스크가 이 구조 위에서 작동한다.

> **이미지 전략 B 적용**
> 현재 보유 이미지(기본/back/rest)를 최대한 활용하고,
> 없는 이미지는 코드로 임시 대체한다.
> 나중에 이미지 추가 시 경로만 교체하면 자동 반영되도록 설계한다.

---

## 2. 이미지 대체 전략

| 항목 | 현재 대체 방법 | 추후 교체 방법 |
|------|--------------|--------------|
| 성장 단계 | 기본 이미지를 비율로 축소/확대 | 단계별 PNG 추가 후 경로 교체 |
| Idle 애니메이션 | 기본 → back → rest 3장 순환 재생 | idle 전용 프레임 PNG 추가 후 교체 |
| 별가루 | 노란 ★ 도형 (tkinter 캔버스) | 별가루 PNG 추가 후 교체 |
| 음식 아이콘 | 텍스트 이모지 (🥩 🍪) | 음식 PNG 추가 후 교체 |
| UI 버튼 | tkinter 기본 버튼 스타일 | 픽셀아트 버튼 PNG 추가 후 교체 |

---

## 3. 폴더 구조

```
tamagotchi/
├── main.py                  # 진입점 - 앱 실행
├── config.py                # 전체 상수 정의
├── requirements.txt         # 의존 라이브러리
│
├── game/
│   ├── __init__.py
│   ├── pet.py               # 펫 데이터/로직 (TASK 04)
│   ├── stats.py             # 스탯 시스템 (TASK 03)
│   ├── timer.py             # 타이머/이벤트 (TASK 09)
│   ├── idle.py              # Idle 애니메이션 (TASK 05)
│   └── minigame.py          # 미니게임 (TASK 07)
│
├── ui/
│   ├── __init__.py
│   ├── main_window.py       # 메인 화면 (TASK 08)
│   ├── hud.py               # 스탯 HUD (TASK 08)
│   ├── character.py         # 캐릭터 렌더링 + AssetLoader (TASK 02)
│   └── dialogs.py           # 팝업/선택창 (TASK 08)
│
├── assets/
│   ├── sprites/
│   │   ├── idle/            # idle 프레임 이미지 (추후 추가)
│   │   ├── 1메무.png
│   │   ├── 1메무_back.png
│   │   ├── 1메무_rest.png
│   │   ├── 2와.png
│   │   ├── 2와_back.png
│   │   ├── 2와_rest.png
│   │   ├── 3미므.png
│   │   ├── 3미므_back.png
│   │   ├── 3미므_rest.png
│   │   ├── 4므모.png
│   │   ├── 4므모_back.png
│   │   ├── 4므모_rest.png
│   │   ├── 5마미.png
│   │   ├── 5마미_back.png
│   │   └── 5마미_rest.png
│   └── sounds/              # 효과음 (선택사항, 추후 추가)
│
├── logs/                    # 이미지 로그 PNG 자동 저장
└── save/                    # 저장 데이터 JSON
```

---

## 4. config.py 상세 내용

전체 게임에서 공통으로 쓰는 상수를 한 곳에 모아둔다.  
수치 조정 시 이 파일만 수정하면 전체 반영된다.

### 윈도우 설정

```python
WINDOW_TITLE  = "픽셀 다마고치"
WINDOW_WIDTH  = 600
WINDOW_HEIGHT = 500
FPS           = 10        # 100ms 간격 갱신 (저사양 대응)
BG_COLOR      = "#FFF8F0" # 배경색
```

### 타이머 설정 (단위: 초)

```python
HUNGER_DECREASE_INTERVAL = 600   # 포만감 감소 (10분)
DUST_SPAWN_MIN           = 600   # 별가루 최소 생성 간격 (10분)
DUST_SPAWN_MAX           = 1200  # 별가루 최대 생성 간격 (20분)
STRESS_TICK_INTERVAL     = 600   # 스트레스 증가 체크 (10분)
GROWTH_INTERVAL          = 3600  # 성장 타이머 (1시간)
EGG_HATCH_TIME           = 30    # 알 부화 (30초)
IDLE_SWITCH_MIN          = 30    # idle 전환 최소 (30초)
IDLE_SWITCH_MAX          = 60    # idle 전환 최대 (60초)
```

### 디버그 모드

```python
DEBUG_MODE       = False  # True 시 타이머 단축
DEBUG_TIME_SCALE = 60     # 10분 → 10초로 단축
```

### 스탯 수치

```python
STAT_MAX         = 10
STAT_MIN         = 0

# 포만감
HUNGER_MEAT      = 4   # 고기
HUNGER_COOKIE    = 2   # 쿠키
HUNGER_DECREASE  = 2   # 자동 감소량

# 애정
AFFECTION_PET    = 2   # 쓰다듬기
AFFECTION_HUG    = 3   # 안아주기
AFFECTION_PLAY   = 5   # 놀아주기
AFFECTION_CLEAN  = 2   # 별가루 치우기
STRESS_REDUCE    = 2   # 애정 행위마다 스트레스 감소

# 스트레스
STRESS_DUST_3    = 1   # 별가루 3개↑ 증가량
STRESS_DUST_5    = 2   # 별가루 5개↑ 증가량
```

### 기분 상태 경계값

```python
MOOD_HAPPY_MAX  = 3   # 스트레스 0~3 → happy
MOOD_NORMAL_MAX = 6   # 스트레스 4~6 → normal
MOOD_SAD_MAX    = 8   # 스트레스 7~8 → sad
MOOD_SICK       = 9   # 스트레스 9   → sick
MOOD_BAD        = 10  # 스트레스 10  → bad (가출)
```

### 성장 조건 최소값

```python
GROWTH_MIN_MEAL      = 5  # 식사 최소 횟수
GROWTH_MIN_AFFECTION = 1  # 애정 행위 최소 횟수
GROWTH_MIN_CARE      = 1  # 케어 최소 횟수
```

### 캐릭터 타입 정의

```python
PET_TYPES = [
    {"id": 1, "name": "메무"},
    {"id": 2, "name": "와"},
    {"id": 3, "name": "미므"},
    {"id": 4, "name": "므모"},
    {"id": 5, "name": "마미"},
]
```

### 성장 단계 정의

```python
STAGES = ["egg", "kid", "teen", "adult"]

# 성장 단계별 이미지 크기 비율 (기본 이미지 기준)
STAGE_SCALE = {
    "egg":   0.5,    # 50% - 임시: 기본 이미지 축소
    "kid":   0.7,    # 70% - 임시: 기본 이미지 축소
    "teen":  0.85,   # 85% - 임시: 기본 이미지 축소
    "adult": 1.0,    # 100% - 기본 이미지 그대로
}
```

### Idle 행동 및 프레임 설정

```python
IDLE_ACTIONS     = ["normal", "sleep", "walk", "cute"]
IDLE_FRAME_COUNT = 3   # 프레임 최대 수

# 임시: idle 프레임 없을 때 기본 이미지로 대체하는 순서
IDLE_FALLBACK_FRAMES = ["기본", "_back", "_rest"]

# idle 발동 조건 (스탯 기반 가중치)
IDLE_WEIGHT = {
    "normal": {"default": 40},               # 기본 40%
    "sleep":  {"hunger_lte": 3, "weight": 40},  # 포만감 3↓ 시 40%
    "walk":   {"stress_lte": 4, "weight": 30},  # 스트레스 4↓ 시 30%
    "cute":   {"affection_gte": 7, "weight": 50}, # 애정 7↑ 시 50%
}
```

### 별가루 설정

```python
DUST_MAX         = 10  # 최대 개수
DUST_STRESS_THR1 = 3   # 스트레스 1단계 임계값
DUST_STRESS_THR2 = 5   # 스트레스 2단계 임계값
DUST_COLOR       = "#FFD700"  # 임시 별가루 색상 (★ 도형)
DUST_SIZE        = 20         # 임시 별가루 크기
```

### 미니게임 설정

```python
MINIGAME_ROUNDS       = 3     # 클리어 필요 성공 횟수
MINIGAME_BAR_SPEED    = 4     # 타이밍 바 속도
MINIGAME_SUCCESS_ZONE = 0.25  # 성공 구간 비율 (전체의 25%)
```

### 이미지 로그 설정

```python
LOG_DIR         = "logs"
LOG_DATE_FORMAT = "%Y%m%d_%H%M%S"  # 파일명 형식
```

### 저장 파일 설정

```python
SAVE_DIR  = "save"
SAVE_FILE = "save/save.json"
```

---

## 5. requirements.txt 내용

```
Pillow>=10.0.0
pyinstaller>=6.0.0
```

> tkinter는 Python 기본 내장이므로 별도 설치 불필요

---

## 6. main.py 역할

- 앱 진입점
- tkinter 루트 윈도우 생성 (600×500 고정)
- `save/save.json` 존재 시 → 자동 불러오기 후 메인 화면
- 저장 파일 없을 시 → 타입 선택 화면으로 진입
- 앱 종료 시 (`WM_DELETE_WINDOW`) → 자동 저장 트리거

---

## 7. 각 모듈 역할 요약

| 파일 | 역할 | 의존 |
|------|------|------|
| `config.py` | 전체 상수 | 없음 |
| `game/stats.py` | 스탯 계산 / 기분 판정 | config |
| `game/pet.py` | 펫 상태, 성장 조건 | stats, config |
| `game/timer.py` | 타이머 통합 관리 | config |
| `game/idle.py` | idle 행동 선택 / 프레임 제어 | config, stats |
| `game/minigame.py` | 미니게임 로직 | config |
| `ui/character.py` | AssetLoader + 스프라이트 렌더링 | Pillow, config |
| `ui/hud.py` | 스탯 바 UI | stats |
| `ui/main_window.py` | 전체 화면 조립 | 모든 모듈 |
| `ui/dialogs.py` | 팝업창 (먹이기, 타입 선택 등) | config |
| `main.py` | 진입점, 저장 / 불러오기 | main_window |

---

## 8. AssetLoader 설계 원칙

이미지 교체가 쉽도록 `character.py` 안의 `AssetLoader`를 아래 원칙으로 설계한다.

```
1. 이미지 로드 시 파일이 없으면 → fallback 이미지로 graceful 처리 (오류 없음)
2. 성장 단계별 이미지 없으면 → 기본 이미지를 STAGE_SCALE 비율로 리사이즈
3. Idle 프레임 없으면 → 기본/back/rest 3장을 순서대로 사용
4. 모든 경로는 config.py 기준으로 관리
5. 앱 시작 시 전체 이미지 미리 로드 → 런타임 끊김 방지
```

---

## 9. 작업 순서

1. 폴더 전체 구조 생성
2. 기존 이미지 파일 `assets/sprites/` 에 복사
3. `config.py` 작성 (전체 상수)
4. 각 모듈 빈 파일 생성 (`__init__.py` 포함)
5. `requirements.txt` 작성
6. `main.py` 기본 틀 작성 (윈도우 600×500 뜨는 것 확인)
7. 가상환경 생성 및 라이브러리 설치 확인

---

## 10. 완료 기준

- [ ] 폴더 구조 생성 완료
- [ ] 기존 이미지 15장 `assets/sprites/` 에 정상 배치
- [ ] `config.py` 전체 상수 작성 완료
- [ ] `main.py` 실행 시 빈 윈도우 600×500 정상 확인
- [ ] `pip install -r requirements.txt` 오류 없이 완료
- [ ] 디버그 모드 (`DEBUG_MODE = True`) 타이머 단축 동작 확인
