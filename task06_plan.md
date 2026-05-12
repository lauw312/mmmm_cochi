# TASK 06 — 별가루/먼지 시스템 상세 계획서

---

## 1. 목표

일정 간격으로 별가루가 자동 생성되고, 클릭으로 제거하면 애정이 오르는 시스템을 구현한다.
별가루 개수에 따라 스트레스 타이머가 자동 연동된다.

---

## 2. DustManager 클래스 설계

### 위치
```
game/dust.py  (신규 파일)
```

### 속성

```python
class DustManager:
    dust_list       : list   # 현재 별가루 목록 [{id, x, y, canvas_item}, ...]
    spawn_timer     : int    # 다음 생성까지 남은 시간 (초)
    max_count       : int    # 최대 개수 (config: DUST_MAX = 10)
```

---

## 3. 별가루 생성 로직

```
spawn_timer 가 0이 되면
  → 현재 dust_list 개수가 DUST_MAX(10) 미만일 때만 생성
  → 캔버스 내 랜덤 위치 (x, y) 결정
      x: 50 ~ WINDOW_WIDTH-50
      y: 80 ~ WINDOW_HEIGHT-150  (HUD, 버튼 영역 제외)
  → dust_list 에 추가
  → 캔버스에 ★ 도형 그리기 (임시)
  → 다음 spawn_timer 랜덤 설정 (DUST_SPAWN_MIN ~ DUST_SPAWN_MAX)
```

---

## 4. 별가루 임시 렌더링 (코드 대체)

```python
# tkinter canvas 에 텍스트로 ★ 그리기
canvas.create_text(
    x, y,
    text="★",
    fill="#FFD700",
    font=("맑은 고딕", 16),
    tags=f"dust_{id}"
)
```

> 추후 별가루 PNG 추가 시 create_image 로 교체

---

## 5. 별가루 클릭 제거 로직

```
캔버스 클릭 이벤트 감지
  → 클릭 좌표와 각 별가루 위치 비교 (반경 20px 이내)
  → 일치하는 별가루 있으면:
      dust_list 에서 제거
      캔버스 아이템 삭제
      stats.do_affection_action("clean") 호출 → 애정 +2, 스트레스 -2
      pet.record_care() 호출 → 케어 카운터 +1
      제거 이펙트 표시 (★ 사라지는 애니메이션)
```

---

## 6. 스트레스 연동 로직

```
stress_tick 타이머(10분)마다
  → dust_count = len(dust_list)
  → dust_count >= 5 → stats.change_stress(+2)
  → dust_count >= 3 → stats.change_stress(+1)
  → dust_count < 3  → 스트레스 증가 없음
```

---

## 7. HUD 연동

```
dust_list 변경 시마다
  → HUD의 별가루 개수 표시 업데이트
  → 별가루 3개↑ 시 경고 색상으로 표시 (주황)
  → 별가루 5개↑ 시 위험 색상으로 표시 (빨강)
```

---

## 8. 제거 이펙트 (임시)

```
별가루 클릭 시
  → 0.1초 간 ★ 크기 1.5배 확대
  → 페이드아웃 효과 (canvas itemconfig 투명도 조절)
  → 삭제
```

---

## 9. 직렬화 / 역직렬화

```python
def to_dict() -> dict
    # 현재 dust_list 위치 정보 저장 (canvas_item 제외)
    # [{id, x, y}, ...]

def from_dict(data: dict)
    # 저장된 위치로 별가루 복원
    # 캔버스에 다시 그리기
```

---

## 10. 작업 순서

1. `game/dust.py` 파일 생성
2. `DustManager` 클래스 기본 구조 구현
3. 별가루 생성 로직 구현
4. 캔버스 ★ 도형 렌더링 구현
5. 클릭 감지 및 제거 로직 구현
6. 스트레스 연동 구현
7. HUD 카운터 연동 구현
8. 제거 이펙트 구현
9. 직렬화 / 역직렬화 구현
10. 생성 / 제거 / 스트레스 연동 통합 테스트

---

## 11. 완료 기준

- [ ] 10~20분 랜덤 간격 별가루 자동 생성 정상 동작
- [ ] 최대 10개 초과 시 생성 중단 확인
- [ ] 클릭 제거 → 애정 +2 / 케어 카운터 +1 정상 동작
- [ ] 별가루 3개↑ → 스트레스 +1 / 5개↑ → +2 정상 동작
- [ ] HUD 별가루 개수 실시간 업데이트 확인
- [ ] 저장 / 불러오기 후 별가루 위치 복원 확인
