# TASK 05 — Idle 애니메이션 시스템 상세 계획서

---

## 1. 목표

펫이 가만히 있을 때 스탯과 시간에 따라 자연스러운 idle 행동을 자동으로 연출한다.
현재는 기본/back/rest 이미지 3장으로 구현하고, 추후 전용 프레임 추가 시 자동 교체된다.

---

## 2. Idle 행동 종류

| 행동 | 키 | 설명 |
|------|-----|------|
| 멍하니 있기 | `normal` | 기본 상태, 항상 가능 |
| 졸기 | `sleep` | 눈을 감고 꾸벅꾸벅 |
| 걷기 | `walk` | 좌우로 살짝 이동 |
| 애교부리기 | `cute` | 통통 튀는 동작 |

---

## 3. IdleController 클래스 설계

### 위치
```
game/idle.py
```

### 속성

```python
class IdleController:
    current_action  : str        # 현재 idle 행동
    current_frame   : int        # 현재 프레임 인덱스
    frame_timer     : int        # 프레임 전환 타이머 (ms)
    switch_timer    : int        # idle 행동 전환 타이머 (초)
    is_interrupted  : bool       # 사용자 인터랙션으로 중단 여부
    frames          : dict       # 로드된 프레임 딕셔너리 (AssetLoader에서 전달)
```

---

## 4. Idle 발동 조건 및 가중치

스탯 상태에 따라 각 idle 행동의 발동 확률이 달라진다.

```python
def get_weights(stats: Stats) -> dict:

    weights = {
        "normal": 40,  # 기본값
        "sleep":  10,
        "walk":   10,
        "cute":   10,
    }

    # 포만감 3 이하 → 졸기 확률 대폭 증가
    if stats.hunger <= 3:
        weights["sleep"] += 40

    # 스트레스 4 이하 → 걷기 확률 증가
    if stats.stress <= 4:
        weights["walk"] += 30

    # 애정 7 이상 → 애교 확률 증가
    if stats.affection >= 7:
        weights["cute"] += 50

    # sick / bad 상태 → normal / sleep 만 가능
    if stats.mood in ("sick", "bad"):
        weights["walk"] = 0
        weights["cute"] = 0

    return weights
```

---

## 5. 프레임 애니메이션 처리

### 임시 (이미지 전략 B)
```
idle 전용 이미지 없음
→ [기본.png → back.png → rest.png] 3장 순환 재생
→ 프레임 간격: 200ms (저사양 대응)
```

### 걷기(walk) 임시 연출
```
이미지 이동 없이 캔버스 x 좌표를 좌우로 ±10px 이동
→ 좌우 왕복 애니메이션 효과
```

### 애교(cute) 임시 연출
```
캔버스 y 좌표를 위아래로 ±8px 이동
→ 통통 튀는 효과
```

### 졸기(sleep) 임시 연출
```
rest.png 고정
→ 캔버스 이미지 투명도 0.7로 낮춤 (PIL ImageEnhance)
→ "Zzz" 텍스트 캐릭터 옆에 표시
```

### 추후 전용 프레임 추가 시
```
idle/{id}{name}_idle_{action}_{1~3}.png 파일 추가
→ AssetLoader 자동 감지 후 전용 프레임으로 교체
→ 코드 수정 없음
```

---

## 6. idle 전환 로직

```
30~60초 랜덤 간격으로 현재 idle 행동 교체
  → get_weights() 로 가중치 계산
  → random.choices() 로 다음 행동 선택
  → current_action 갱신
  → current_frame = 0 초기화
  → 프레임 애니메이션 시작
```

---

## 7. 사용자 인터랙션 처리

```
버튼 클릭 / 드래그 등 인터랙션 발생 시
  → is_interrupted = True
  → idle 애니메이션 즉시 중단
  → 인터랙션 애니메이션 재생 (쓰다듬기, 안기 등)
  → 인터랙션 종료 후 3초 뒤 idle 재개
  → is_interrupted = False
```

---

## 8. 타이머 연동

```
game/timer.py 와 연동
  → 200ms 마다 → 프레임 전환 tick
  → 30~60초 마다 → idle 행동 전환 tick
  → 인터랙션 종료 3초 후 → idle 재개 tick
```

---

## 9. UI 연동 (character.py 와 연결)

```
IdleController.get_current_image() → 현재 표시할 PIL.Image 반환
IdleController.get_offset() → 캔버스 좌표 오프셋 (x, y) 반환 (walk/cute 연출용)
IdleController.get_overlay_text() → 오버레이 텍스트 반환 (sleep의 "Zzz" 등)
```

---

## 10. 작업 순서

1. `game/idle.py` 파일 생성
2. `IdleController` 클래스 기본 구조 구현
3. `get_weights()` 가중치 계산 구현
4. 프레임 순환 재생 구현 (기본/back/rest fallback)
5. walk / cute / sleep 임시 연출 구현
6. idle 전환 타이머 연동
7. 인터랙션 중단 / 재개 처리 구현
8. `get_current_image()` / `get_offset()` 반환 구현
9. UI 연동 테스트

---

## 11. 완료 기준

- [ ] 기본/back/rest 3장 순환 프레임 정상 재생
- [ ] 스탯 조건별 가중치 계산 정확히 동작
- [ ] walk 좌우 이동 연출 정상 동작
- [ ] cute 상하 이동 연출 정상 동작
- [ ] sleep Zzz 텍스트 오버레이 정상 표시
- [ ] 30~60초 랜덤 간격 idle 전환 정상 동작
- [ ] 인터랙션 시 idle 중단 → 3초 후 재개 정상 동작
- [ ] sick/bad 상태 시 walk/cute 발동 안 됨 확인
