# TASK 02 — 이미지 에셋 정리 및 AssetLoader 구현 상세 계획서

---

## 1. 목표

기존 보유 이미지를 규칙에 맞게 정리하고,
없는 이미지는 코드로 graceful하게 대체하는 `AssetLoader`를 구현한다.
이후 모든 렌더링 모듈이 `AssetLoader`를 통해서만 이미지를 가져온다.

> **이미지 전략 B 적용**
> 파일이 없어도 오류 없이 fallback 처리.
> 나중에 이미지 추가 시 파일만 넣으면 자동 반영.

---

## 2. 현재 보유 이미지 현황

| 캐릭터 | 기본 | _back | _rest | idle 프레임 | 성장단계별 |
|--------|:----:|:-----:|:-----:|:-----------:|:---------:|
| 1 메무 | ✅ | ✅ | ✅ | ❌ (코드 대체) | ❌ (크기 대체) |
| 2 와   | ✅ | ✅ | ✅ | ❌ (코드 대체) | ❌ (크기 대체) |
| 3 미므 | ✅ | ✅ | ✅ | ❌ (코드 대체) | ❌ (크기 대체) |
| 4 므모 | ✅ | ✅ | ✅ | ❌ (코드 대체) | ❌ (크기 대체) |
| 5 마미 | ✅ | ✅ | ✅ | ❌ (코드 대체) | ❌ (크기 대체) |

---

## 3. 이미지 파일명 규칙

### 기본 이미지 (현재 보유)
```
assets/sprites/
├── 1메무.png
├── 1메무_back.png
├── 1메무_rest.png
├── 2와.png
├── 2와_back.png
├── 2와_rest.png
├── 3미므.png
├── 3미므_back.png
├── 3미므_rest.png
├── 4므모.png
├── 4므모_back.png
├── 4므모_rest.png
├── 5마미.png
├── 5마미_back.png
└── 5마미_rest.png
```

### 성장단계별 이미지 (추후 추가 시)
```
assets/sprites/
├── 1메무_egg.png        # 알 단계
├── 1메무_kid.png        # 키즈 단계
├── 1메무_teen.png       # 청소년 단계
└── 1메무_adult.png      # 청년 단계 (= 기본 이미지와 동일해도 됨)
```

### Idle 프레임 이미지 (추후 추가 시)
```
assets/sprites/idle/
├── 1메무_idle_normal_1.png
├── 1메무_idle_normal_2.png
├── 1메무_idle_normal_3.png
├── 1메무_idle_sleep_1.png
├── 1메무_idle_sleep_2.png
├── 1메무_idle_sleep_3.png
├── 1메무_idle_walk_1.png
├── 1메무_idle_walk_2.png
├── 1메무_idle_walk_3.png
├── 1메무_idle_cute_1.png
├── 1메무_idle_cute_2.png
└── 1메무_idle_cute_3.png
```

> 나머지 캐릭터도 동일한 규칙 적용 (2와_, 3미므_, 4므모_, 5마미_)

---

## 4. AssetLoader 클래스 설계

### 위치
```
ui/character.py 내부에 정의
```

### 로드 대상
```
1. 기본 이미지       : {id}{name}.png
2. back 이미지       : {id}{name}_back.png
3. rest 이미지       : {id}{name}_rest.png
4. 성장단계 이미지   : {id}{name}_{stage}.png  (없으면 기본 이미지 리사이즈)
5. idle 프레임       : idle/{id}{name}_idle_{action}_{frame}.png  (없으면 fallback)
```

### 로드 흐름

```
앱 시작
  └─ AssetLoader.load_all()
        ├─ 캐릭터별 기본 이미지 로드 (기본/back/rest)
        ├─ 성장단계별 이미지 로드
        │     └─ 파일 없으면 → 기본 이미지를 STAGE_SCALE 비율로 리사이즈
        └─ Idle 프레임 로드
              └─ 파일 없으면 → [기본, back, rest] 순서로 fallback
```

### fallback 처리 상세

| 상황 | 대체 방법 |
|------|----------|
| 기본 이미지 없음 | 흰 사각형 + 캐릭터 이름 텍스트 |
| 성장단계 이미지 없음 | 기본 이미지를 STAGE_SCALE 비율로 리사이즈 |
| idle 프레임 없음 | [기본 → back → rest] 3장 순환 |
| idle 특정 프레임 없음 | 직전 프레임 반복 사용 |

### 반환 구조 (딕셔너리)

```python
assets = {
    1: {  # 캐릭터 id
        "base": {
            "default": PIL.Image,
            "back":    PIL.Image,
            "rest":    PIL.Image,
        },
        "stage": {
            "egg":   PIL.Image,   # 기본 이미지 50% 리사이즈
            "kid":   PIL.Image,   # 기본 이미지 70% 리사이즈
            "teen":  PIL.Image,   # 기본 이미지 85% 리사이즈
            "adult": PIL.Image,   # 기본 이미지 100%
        },
        "idle": {
            "normal": [PIL.Image, PIL.Image, PIL.Image],  # 3프레임
            "sleep":  [PIL.Image, PIL.Image, PIL.Image],
            "walk":   [PIL.Image, PIL.Image, PIL.Image],
            "cute":   [PIL.Image, PIL.Image, PIL.Image],
        }
    },
    2: { ... },
    ...
}
```

---

## 5. 임시 대체 요소 구현 (코드로 그리기)

### 별가루 (tkinter Canvas)
```
- 노란 ★ 텍스트 or polygon 도형으로 그리기
- 크기: 20px
- 색상: #FFD700
- 클릭 이벤트 바인딩 가능하도록 canvas item tag 부여
```

### 음식 아이콘 (tkinter 버튼 텍스트)
```
- 고기 버튼: "🥩 고기"
- 쿠키 버튼: "🍪 쿠키"
- 추후 PNG 추가 시 버튼 이미지로 교체
```

### UI 버튼 스타일 (임시)
```
- tkinter Button 기본 스타일
- 배경색: #FFD0E8 (분홍 계열)
- 폰트: 맑은 고딕 10pt bold
- relief: GROOVE
- 추후 픽셀아트 버튼 PNG로 교체
```

### 알(egg) 단계 임시 표현
```
- 기본 이미지를 50% 리사이즈
- 흰색 타원을 위에 반투명 오버레이
- 추후 알 전용 PNG로 교체
```

---

## 6. 이미지 처리 기술 스펙

### 사용 라이브러리
```
Pillow (PIL) - 이미지 로드, 리사이즈, 투명배경 처리
tkinter.PhotoImage - tkinter 캔버스 렌더링용 변환
```

### PNG 투명배경 처리
```python
# RGBA 모드로 로드하여 투명배경 유지
img = Image.open(path).convert("RGBA")

# tkinter 렌더링 시 PhotoImage로 변환
tk_img = ImageTk.PhotoImage(img)
```

### 리사이즈 방식
```python
# LANCZOS 필터 사용 (고품질, 저사양도 충분히 처리 가능)
img_resized = img.resize(
    (int(w * scale), int(h * scale)),
    Image.LANCZOS
)
```

### 성능 최적화
```
- 앱 시작 시 전체 이미지 미리 로드 (런타임 끊김 방지)
- PhotoImage 객체는 참조 유지 (GC 방지)
- 동일 이미지 중복 로드 방지 (캐싱 딕셔너리 활용)
```

---

## 7. 작업 순서

1. 기존 이미지 15장 `assets/sprites/` 에 배치 확인
2. `ui/character.py` 파일 생성
3. `AssetLoader` 클래스 구현
   - `load_all()` 메서드
   - 기본 이미지 로드
   - 성장단계 리사이즈 처리
   - idle fallback 처리
4. 별가루 도형 그리기 함수 구현
5. 임시 버튼 스타일 정의
6. 로드 테스트 (각 캐릭터 이미지 정상 출력 확인)

---

## 8. 완료 기준

- [ ] 기존 이미지 15장 정상 로드 확인
- [ ] 성장단계별 리사이즈 (egg 50% / kid 70% / teen 85% / adult 100%) 확인
- [ ] idle fallback: 기본→back→rest 순환 정상 동작 확인
- [ ] 파일 없는 경우 오류 없이 fallback 처리 확인
- [ ] 별가루 ★ 도형 캔버스에 정상 렌더링 확인
- [ ] 앱 시작 시 전체 이미지 미리 로드 완료 확인
- [ ] 추후 이미지 추가 시 파일만 넣으면 자동 반영되는 구조 확인
