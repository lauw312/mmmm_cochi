# TASK 09 — 타이머 및 이벤트 루프 상세 계획서

---

## 1. 목표

게임 내 모든 시간 기반 이벤트(포만감 감소, 별가루 생성, 스트레스 증가,
성장 타이머, idle 전환 등)를 하나의 타이머 시스템으로 통합 관리한다.

---

## 2. TimerManager 클래스 설계

### 위치
```
game/timer.py
```

### 설계 원칙
```
tkinter after() 기반으로 구현 (별도 스레드 없음)
→ 저사양 PC 안정성 확보
→ tkinter UI와 충돌 없음
→ 창 최소화 시 타이머 일시정지 가능
```

### 속성

```python
class TimerManager:
    root            : tk.Tk   # tkinter 루트 윈도우
    timers          : dict    # 등록된 타이머 목록
    is_paused       : bool    # 일시정지 여부
    debug_scale     : int     # 디버그 타임 스케일 (config.DEBUG_TIME_SCALE)
```

---

## 3. 타이머 목록

| 타이머 이름 | 간격 | 역할 |
|------------|------|------|
| `hunger_tick` | 600초 (10분) | 포만감 -2 자동 감소 |
| `dust_spawn` | 600~1200초 랜덤 | 별가루 자동 생성 |
| `stress_tick` | 600초 (10분) | 스트레스 증가 체크 |
| `growth_tick` | 1초 | 성장 타이머 elapsed +1 |
| `egg_hatch` | 30초 | 알 부화 (1회성) |
| `idle_frame` | 200ms | idle 프레임 전환 |
| `idle_switch` | 30~60초 랜덤 | idle 행동 전환 |
| `interaction_resume` | 3초 (1회성) | 인터랙션 후 idle 재개 |
| `log_daily` | 86400초 (24시간) | 하루 1회 정기 로그 |

---

## 4. 타이머 등록 / 해제 인터페이스

```python
def register(name: str, interval_sec: float, callback: callable, repeat: bool = True)
    # 타이머 등록
    # repeat=False : 1회성 타이머 (egg_hatch 등)

def unregister(name: str)
    # 타이머 해제

def pause_all()
    # 모든 타이머 일시정지

def resume_all()
    # 모든 타이머 재개
```

---

## 5. 디버그 모드 연동

```python
if config.DEBUG_MODE:
    실제 interval_sec / config.DEBUG_TIME_SCALE 로 실행
    예) 600초 → 10초로 단축
    예) 3600초 → 60초로 단축
```

---

## 6. 창 최소화 / 복원 처리

```
root.bind("<Unmap>")  → 창 최소화 시 pause_all() 호출
root.bind("<Map>")    → 창 복원 시 resume_all() 호출

주의:
  일시정지 중 경과한 실제 시간은 반영하지 않음
  (게임 내 시간 = 앱 활성화 시간 기준)
```

---

## 7. 타이머 상태 저장 / 복원

```python
def to_dict() -> dict
    # 각 타이머의 남은 시간 저장
    # {timer_name: remaining_seconds}

def from_dict(data: dict)
    # 저장된 남은 시간으로 타이머 복원
    # 앱 재실행 후 이어서 플레이 가능
```

---

## 8. 이벤트 콜백 연결 구조

```
TimerManager
  hunger_tick   → stats.tick_hunger()
  dust_spawn    → dust_manager.spawn_dust()
  stress_tick   → stats.tick_stress(dust_count)
  growth_tick   → pet.stage_elapsed += 1
                  pet.can_evolve() → True 시 pet.evolve()
  egg_hatch     → pet.evolve() (알 → 키즈)
  idle_frame    → idle_controller.next_frame()
  idle_switch   → idle_controller.switch_action()
  log_daily     → log_manager.save_snapshot("daily")
```

---

## 9. 작업 순서

1. `game/timer.py` 파일 생성
2. `TimerManager` 기본 구조 구현
3. `register` / `unregister` 구현
4. `pause_all` / `resume_all` 구현
5. 디버그 스케일 적용 구현
6. 창 최소화 / 복원 이벤트 바인딩
7. 타이머 직렬화 / 역직렬화 구현
8. 각 콜백 연결 (stats, pet, dust, idle, log)
9. 전체 타이머 통합 테스트

---

## 10. 완료 기준

- [ ] 모든 타이머 정상 발동 확인
- [ ] 디버그 모드 타이머 단축 정상 동작 (600초 → 10초)
- [ ] 창 최소화 → 타이머 정지 / 복원 → 재개 확인
- [ ] 1회성 타이머 (egg_hatch) 1회 후 자동 해제 확인
- [ ] 랜덤 간격 타이머 (dust_spawn, idle_switch) 정상 동작
- [ ] 저장 후 재실행 시 타이머 남은 시간 복원 확인
- [ ] 타이머 콜백 연결 전체 정상 동작 확인
