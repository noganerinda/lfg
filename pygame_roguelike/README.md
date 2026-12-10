# 텍스트 로그라이크 (pygame → pygbag → Render)

## 폴더
- `data.py`  아이템/적/이벤트/설정 (여기만 수정)
- `core.py`  게임 로직 (pygame 없음)
- `main.py`  화면/입력 (pygame)
- `assets/font.ttf`  **직접 넣어야 함.** 한글 TTF(예: 나눔고딕, Noto Sans KR 등 라이선스 확인) 를 이 이름으로 저장

## 로컬 실행
    pip install pygame-ce
    python main.py

## Render 배포 (Static Site)
저장소에 이 폴더 내용을 올린 뒤 Render에서 New > Static Site:
- Build Command:  `pip install pygbag && python -m pygbag --build .`
- Publish Directory:  `build/web`
(폴더가 저장소 하위 경로라면 Root Directory 에 그 경로를 지정)

## 아이템 목록 갱신 (엑셀 → 게임)
1. 엑셀에서 "CSV UTF-8(쉼표로 분리)"로 저장해 `items.csv` 덮어쓰기
2. `python import_items.py items.csv` → `items_data.py` 재생성 (이 파일을 같이 커밋)
- 획득 방법 열: `기본`(상자/이벤트 랜덤) · `특정 이벤트에서 획득` · `보스 처치`
- 특수능력 열의 `a+3` 같은 값은 착용 중 스탯 보정으로, 나머지 글은 설명 문구로 저장됨
