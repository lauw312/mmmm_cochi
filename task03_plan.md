# TASK 03 - 스탯 시스템 구현 상세 계획

---

## 1. 목표

다마고치의 핵심 상태값인 `허기`, `애정`, `스트레스`를 관리하는 스탯 시스템을 구현한다.

모든 스탯은 `0~10` 범위 안에서만 유지되며, UI와 다른 게임 시스템은 이 모듈을 통해서만 스탯을 변경한다.

---

## 2. 구현 위치

```text
tamagotchi/game/stats.py
```

---

## 3. Stats 클래스 설계

### 기본 속성

```python
class Stats:
    hunger: int      # 허기, 0~10
    affection: int   # 애정, 0~10
    stress: int      # 스트레스, 0~10
```

### 초기값

권장 초기값:

```python
hunger = 8
affection = 5
stress = 0
```

초기값도 반드시 `config.STAT_MIN`과 `config.STAT_MAX` 범위로 보정한다.

---

## 4. 기분 상태 계산

`mood`는 저장하지 않고 `stress` 값을 기준으로 매번 계산한다.

```python
@property
def mood(self) -> str:
    ...
```

| 스트레스 | 반환값 |
|---:|---|
| 0~3 | `"happy"` |
| 4~6 | `"normal"` |
| 7~8 | `"sad"` |
| 9 | `"sick"` |
| 10 | `"bad"` |

기준값은 `config.py`의 다음 상수를 사용한다.

```python
MOOD_HAPPY_MAX
MOOD_NORMAL_MAX
MOOD_SAD_MAX
MOOD_SICK
MOOD_BAD
```

---

## 5. 스탯 변경 메서드

### 공통 규칙

모든 변경은 내부 clamp 함수를 거친다.

```python
def _clamp(value: int) -> int:
    return max(config.STAT_MIN, min(config.STAT_MAX, value))
```

### 직접 변경 메서드

```python
def change_hunger(self, amount: int) -> None
def change_affection(self, amount: int) -> None
def change_stress(self, amount: int) -> None
```

동작 규칙:

- 변경 전 값과 변경 후 값이 다를 때만 change callback을 호출한다.
- 값은 항상 `0~10` 범위 안에 머문다.
- `stress`가 `10`에 도달하면 runaway callback을 호출한다.

---

## 6. 행동별 스탯 처리

### 먹이 주기

```python
def feed(self, food_type: str) -> None:
    ...
```

| food_type | 효과 |
|---|---:|
| `"meat"` | 허기 `+4` |
| `"cookie"` | 허기 `+2` |

사용 상수:

```python
HUNGER_MEAT
HUNGER_COOKIE
```

알 수 없는 `food_type`은 `ValueError`를 발생시킨다.

### 애정 행동

```python
def do_affection_action(self, action: str) -> bool:
    ...
```

| action | 효과 |
|---|---:|
| `"pet"` | 애정 `+2`, 스트레스 `-2` |
| `"hug"` | 애정 `+3`, 스트레스 `-2` |
| `"play"` | 애정 `+5`, 스트레스 `-2` |
| `"clean"` | 애정 `+2`, 스트레스 `-2` |

사용 상수:

```python
AFFECTION_PET
AFFECTION_HUG
AFFECTION_PLAY
AFFECTION_CLEAN
STRESS_REDUCE
```

제한 규칙:

- `mood == "sick"` 또는 `mood == "bad"` 상태에서는 `"hug"`와 `"play"`를 막는다.
- 막힌 경우 스탯을 변경하지 않고 `False`를 반환한다.
- 정상 처리된 경우 `True`를 반환한다.
- 알 수 없는 `action`은 `ValueError`를 발생시킨다.

---

## 7. 시간 기반 tick 처리

### 허기 감소

```python
def tick_hunger(self) -> None:
    ...
```

효과:

- 허기 `-2`
- `0` 아래로 내려가지 않는다.

사용 상수:

```python
HUNGER_DECREASE
```

### 먼지 개수 기반 스트레스 증가

```python
def tick_stress(self, dust_count: int) -> None:
    ...
```

| dust_count | 효과 |
|---:|---:|
| 0~2 | 변화 없음 |
| 3~4 | 스트레스 `+1` |
| 5 이상 | 스트레스 `+2` |

사용 상수:

```python
DUST_STRESS_THR1
DUST_STRESS_THR2
STRESS_DUST_3
STRESS_DUST_5
```

---

## 8. 이벤트 callback 시스템

UI가 스탯 변화를 즉시 반영할 수 있도록 callback 등록 기능을 제공한다.

```python
def on_change(self, callback: Callable[[str, int, int], None]) -> None
def on_runaway(self, callback: Callable[[], None]) -> None
```

change callback 호출 형식:

```python
callback(stat_name, old_value, new_value)
```

예시:

```python
stats.on_change(lambda name, old, new: print(name, old, new))
stats.on_runaway(lambda: print("runaway"))
```

주의사항:

- 같은 값으로 변경된 경우 callback을 호출하지 않는다.
- `stress == 10`이 된 순간 runaway callback을 호출한다.
- 이미 `stress == 10`인 상태에서 다시 `10`으로 clamp되는 경우 중복 호출하지 않는다.

---

## 9. 저장/불러오기 직렬화

TASK 10의 저장 시스템에서 재사용할 수 있도록 dict 변환 메서드를 제공한다.

```python
def to_dict(self) -> dict[str, int]:
    ...

@classmethod
def from_dict(cls, data: dict[str, int]) -> "Stats":
    ...
```

저장 형식:

```json
{
  "hunger": 8,
  "affection": 5,
  "stress": 0
}
```

불러오기 규칙:

- 누락된 값은 기본값을 사용한다.
- 범위를 벗어난 값은 `0~10`으로 보정한다.
- 숫자가 아닌 값은 기본값을 사용하거나 `ValueError` 없이 안전하게 처리한다.

---

## 10. 구현 순서

1. `tamagotchi/game/stats.py`에 `Stats` 클래스 작성
2. 기본값, clamp, 직접 변경 메서드 구현
3. `mood` 계산 property 구현
4. `feed`, `do_affection_action` 구현
5. `tick_hunger`, `tick_stress` 구현
6. change/runaway callback 등록 및 호출 구현
7. `to_dict`, `from_dict` 구현
8. 간단한 단위 테스트 또는 수동 검증 코드로 동작 확인

---

## 11. 수동 검증 항목

- [ ] `Stats()` 생성 시 기본값이 정상 설정된다.
- [ ] `change_hunger`, `change_affection`, `change_stress`가 `0~10` 범위를 넘지 않는다.
- [ ] `stress` 값에 따라 `mood`가 정확히 반환된다.
- [ ] `feed("meat")`, `feed("cookie")`가 허기를 올린다.
- [ ] `do_affection_action("pet")`이 애정을 올리고 스트레스를 낮춘다.
- [ ] sick/bad 상태에서 `"hug"`, `"play"`가 차단된다.
- [ ] `tick_hunger()`가 허기를 `2` 낮춘다.
- [ ] `tick_stress(3)`, `tick_stress(5)`가 기준대로 스트레스를 올린다.
- [ ] 스탯 변경 시 change callback이 호출된다.
- [ ] 스트레스가 `10`에 도달할 때 runaway callback이 호출된다.
- [ ] `to_dict`와 `from_dict`로 저장/복원이 가능하다.

---

## 12. 완료 기준

- [ ] `tamagotchi/game/stats.py`만으로 스탯 변경 규칙을 일관되게 처리한다.
- [ ] 모든 수치 기준은 하드코딩하지 않고 `config.py` 상수를 사용한다.
- [ ] UI, 타이머, 먼지, 미니게임 시스템이 호출할 공개 메서드가 준비되어 있다.
- [ ] 저장 시스템에서 사용할 직렬화 인터페이스가 준비되어 있다.
- [ ] 잘못된 입력이나 범위 초과 값으로 앱이 깨지지 않는다.
