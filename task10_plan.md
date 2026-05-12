# TASK 10 — 저장 및 이미지 로그 시스템 상세 계획서

---

## 1. 목표

게임 상태를 JSON으로 자동 저장/불러오기 하고,
주요 이벤트 발생 시 PNG 스냅샷 이미지를 로그로 남긴다.

---

## 2. 저장 시스템 (JSON)

### 저장 파일 위치
```
save/save.json
```

### 저장 데이터 구조

```json
{
  "version": "1.0",
  "saved_at": "2025-01-01T12:00:00",
  "pet": {
    "type_id": 1,
    "name": "메무",
    "stage": "teen",
    "meal_count": 3,
    "affection_count": 2,
    "care_count": 1,
    "stage_elapsed": 1800
  },
  "stats": {
    "hunger": 7,
    "affection": 5,
    "stress": 3
  },
  "dust": [
    {"id": 1, "x": 120, "y": 200},
    {"id": 2, "x": 340, "y": 150}
  ],
  "timers": {
    "hunger_tick": 245,
    "dust_spawn": 430,
    "stress_tick": 198,
    "growth_tick": 1800,
    "log_daily": 3200
  }
}
```

### 저장 트리거
```
- 앱 정상 종료 시 (WM_DELETE_WINDOW)
- 레벨업 시
- 가출 발생 시
- 5분마다 자동 저장 (백업용)
```

### 불러오기 트리거
```
- 앱 실행 시 save/save.json 존재 여부 확인
  → 존재: 데이터 복원 후 메인 화면 진입
  → 없음: 타입 선택 화면으로 진입
```

### SaveManager 클래스

```python
class SaveManager:
    def save(pet, stats, dust_manager, timer_manager)
        # 전체 상태 직렬화 후 JSON 저장

    def load() -> dict
        # JSON 불러오기 후 반환
        # 파일 없거나 파싱 오류 시 None 반환

    def delete()
        # 저장 파일 삭제 (새로 키우기 시)
```

---

## 3. 이미지 로그 시스템 (PNG 스냅샷)

### 저장 위치
```
logs/YYYYMMDD_HHMMSS_{event}.png
예) logs/20250101_120000_hatch.png
예) logs/20250101_130000_levelup.png
예) logs/20250101_230000_runaway.png
예) logs/20250101_235900_daily.png
```

### 스냅샷 이벤트 목록

| 이벤트 | 파일명 suffix | 트리거 |
|--------|-------------|--------|
| 부화 | `_hatch` | 알 → 키즈 |
| 레벨업 | `_levelup` | 모든 단계 전환 |
| 가출 | `_runaway` | 스트레스 10 |
| 정기 로그 | `_daily` | 하루 1회 자동 |

### 스냅샷 이미지 구성

```
┌─────────────────────────────────────┐
│  🐣 픽셀 다마고치              날짜  │  ← 상단 헤더
├─────────────────────────────────────┤
│                                     │
│           [캐릭터 이미지]            │  ← 캐릭터 (중앙)
│                                     │
├─────────────────────────────────────┤
│  포만감: ████████░░  8/10           │
│  애정:   ██████░░░░  6/10           │  ← 스탯 정보
│  스트레스: ███░░░░░░░  3/10         │
│  기분: 😊 happy                     │
├─────────────────────────────────────┤
│  캐릭터: 메무  단계: 청소년          │  ← 캐릭터 정보
│  이벤트: 레벨업!                    │
└─────────────────────────────────────┘
  크기: 400 × 300px
```

### LogManager 클래스

```python
class LogManager:
    def save_snapshot(event: str, pet, stats)
        # 스냅샷 이미지 생성 후 PNG 저장
        # Pillow로 캐릭터 + 스탯 합성

    def get_recent_logs(count: int = 10) -> list
        # 최근 로그 파일 목록 반환 (썸네일용)

    def cleanup_old_logs(keep: int = 30)
        # 오래된 로그 자동 삭제 (30개 초과 시)
```

---

## 4. 스냅샷 이미지 생성 방법 (Pillow)

```python
from PIL import Image, ImageDraw, ImageFont

def create_snapshot(pet, stats, event_name):
    # 1. 빈 캔버스 생성 (400×300, 배경색 #FFF8F0)
    img = Image.new("RGBA", (400, 300), "#FFF8F0")
    draw = ImageDraw.Draw(img)

    # 2. 캐릭터 이미지 붙이기 (중앙 배치)
    char_img = asset_loader.get_image(pet.type_id, pet.stage)
    img.paste(char_img, (150, 60), char_img)

    # 3. 스탯 바 그리기
    draw_stat_bar(draw, "포만감", stats.hunger, y=180)
    draw_stat_bar(draw, "애정",   stats.affection, y=200)
    draw_stat_bar(draw, "스트레스", stats.stress, y=220)

    # 4. 텍스트 정보 추가
    draw.text((10, 10), f"🐣 {pet.name} | {event_name}", fill="#333333")
    draw.text((10, 260), datetime.now().strftime("%Y-%m-%d %H:%M"), fill="#999999")

    # 5. PNG 저장
    img.save(f"logs/{timestamp}_{event_name}.png")
```

---

## 5. 로그 뷰어 (선택 구현)

```
메인 화면 내 [로그 보기] 버튼 (청년 단계에서 활성화)
  → 소형 팝업 윈도우
  → 최근 10개 로그 썸네일 그리드 표시
  → 클릭 시 원본 이미지 확대 표시
```

---

## 6. 작업 순서

1. `game/save_manager.py` 파일 생성
2. `SaveManager` 클래스 구현 (save / load / delete)
3. 자동 저장 타이머 등록 (5분마다)
4. 앱 종료 시 저장 연동
5. 앱 시작 시 불러오기 연동
6. `game/log_manager.py` 파일 생성
7. `LogManager` 클래스 구현
8. Pillow 스냅샷 이미지 생성 구현
9. 이벤트별 스냅샷 트리거 연동 (부화, 레벨업, 가출, 정기)
10. 로그 뷰어 팝업 구현 (선택)
11. 저장/불러오기 / 로그 생성 통합 테스트

---

## 7. 완료 기준

- [ ] 앱 종료 → save.json 정상 저장 확인
- [ ] 앱 재실행 → 저장 데이터 정상 복원 확인
- [ ] 새로 키우기 → save.json 삭제 + 초기화 확인
- [ ] 부화 / 레벨업 / 가출 시 PNG 로그 자동 생성 확인
- [ ] 하루 1회 정기 로그 생성 확인
- [ ] 스냅샷 이미지에 캐릭터 + 스탯 정보 정상 표시 확인
- [ ] 30개 초과 시 오래된 로그 자동 삭제 확인
