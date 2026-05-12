# TASK 04 — 성장 시스템 구현 상세 계획서

---

## 1. 목표

펫의 4단계 성장 조건, 레벨업 처리, 단계별 행동 제한 로직을 구현한다.

---

## 2. Pet 클래스 설계

### 위치
```
game/pet.py
```

### 속성

```python
class Pet:
    type_id   : int    # 캐릭터 타입 (1~5)
    name      : str    # 캐릭터 이름 (메무/와/미므/므모/마미)
    stage     : str    # 현재 성장단계 ("egg"/"kid"/"teen"/"adult")
    stats     : Stats  # 스탯 객체 (TASK 03)

    # 성장 카운터
    meal_count      : int  # 식사 횟수
    affection_count : int  # 애정 행위 횟수
    care_count      : int  # 케어(별가루 치우기) 횟수

    # 성장 타이머
    stage_elapsed   : int  # 현재 단계 경과 시간 (초)
```

---

## 3. 성장 조건 정의

| 단계 전환 | 시간 조건 | 행동 조건 |
|----------|----------|----------|
| 알 → 키즈 | 30초 경과 | 없음 (자동 부화) |
| 키즈 → 청소년 | 1시간 경과 | 식사 5회↑ + 애정(쓰다듬·안기) 1회↑ + 케어 1회↑ |
| 청소년 → 청년 | 1시간 경과 | 식사 5회↑ + 애정(놀기·쓰다듬·안기) 1회↑ + 케어 1회↑ |
| 청년 | 최종 단계 | 모든 기능 해금 |

---

## 4. 단계별 가능 행동 정의

```python
STAGE_ACTIONS = {
    "egg": [],  # 모든 행동 불가 (자동 부화 대기)
    "kid": [
        "feed",       # 먹이기
        "pet",        # 쓰다듬기
        "hug",        # 안아주기
        "clean",      # 별가루 치우기
    ],
    "teen": [
        "feed",
        "pet",
        "hug",
        "play",       # 놀아주기 (미니게임) 추가
        "clean",
    ],
    "adult": [
        "feed",
        "pet",
        "hug",
        "play",
        "clean",
        "restart",    # 새로 키우기 추가
    ],
}
```

> UI에서 불가능한 행동 버튼은 완전히 숨김 처리

---

## 5. 메서드 설계

### 성장 조건 체크

```python
def can_evolve() -> bool
    # 현재 단계의 시간 + 행동 조건 모두 충족 여부 반환
```

### 레벨업 처리

```python
def evolve()
    # 다음 단계로 전환
    # 카운터 초기화 (meal_count, affection_count, care_count)
    # 레벨업 콜백 호출
    # 새 단계 이미지 로드 트리거
```

### 행동 가능 여부 체크

```python
def can_do(action: str) -> bool
    # 현재 단계에서 해당 행동 가능 여부
    # sick 상태 추가 체크 (hug, play 차단)
```

### 카운터 증가

```python
def record_meal()       # 식사 횟수 +1
def record_affection()  # 애정 횟수 +1
def record_care()       # 케어 횟수 +1
```

### 새로 키우기

```python
def restart()
    # stage = "egg" 로 초기화
    # 모든 스탯 초기값으로 리셋
    # 카운터 초기화
    # 타입은 새로 선택하도록 타입선택 화면 호출
```

### 직렬화 / 역직렬화

```python
def to_dict() -> dict
def from_dict(data: dict)
```

---

## 6. 성장 타이머 연동

```
timer.py 의 GROWTH_INTERVAL (3600초) 틱마다
→ pet.stage_elapsed += 1
→ pet.can_evolve() 체크
→ True 시 pet.evolve() 호출
```

---

## 7. 레벨업 연출 (UI 연동)

```
evolve() 호출 시 콜백으로 UI에 전달
→ 레벨업 메시지 팝업 표시
→ 캐릭터 이미지 새 단계로 교체
→ 버튼 패널 재구성 (새 행동 버튼 표시)
```

---

## 8. 작업 순서

1. `game/pet.py` 파일 생성
2. `Pet` 클래스 기본 속성 구현
3. `STAGE_ACTIONS` 정의
4. 성장 조건 체크 메서드 구현
5. `evolve()` 레벨업 처리 구현
6. `can_do()` 행동 가능 여부 구현
7. 카운터 메서드 구현
8. `restart()` 새로 키우기 구현
9. 직렬화/역직렬화 구현
10. 성장 타이머 연동 테스트

---

## 9. 완료 기준

- [ ] 알 → 키즈 30초 자동 부화 정상 동작
- [ ] 키즈 → 청소년 조건(시간 + 식사 5회 + 애정 + 케어) 정상 체크
- [ ] 청소년 → 청년 조건 정상 체크
- [ ] 단계별 가능 행동 목록 정확히 반환
- [ ] sick 상태 시 hug / play 추가 차단 동작
- [ ] 레벨업 콜백 정상 호출 확인
- [ ] 새로 키우기 후 egg 단계 초기화 확인
- [ ] to_dict / from_dict 정합성 확인
