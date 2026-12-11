# 텍스트 로그라이크 (pygame → pygbag → Render)

## 폴더
- `data.py`        설정/적/보스/이벤트 (여기를 수정)
- `items.csv`      아이템 표 → `python import_items.py items.csv` → `items_data.py` 생성
- `core.py`        게임 로직 (pygame 없음)
- `main.py`        화면/입력 (pygame)
- `assets/font.ttf` **직접 넣어야 함.** 한글 TTF(나눔고딕 등, 라이선스 확인)를 이 이름으로 저장.
                   없으면 웹에서 한글이 네모로 보입니다.
- `requirements.txt`, `render.yaml`  배포용

## 내 컴퓨터에서 실행 (먼저 이걸로 확인)
    pip install -r requirements.txt
    python main.py

## Render 배포 — 반드시 "Static Site"
pygame 은 창을 띄우는 라이브러리라 Render 의 일반 Web Service(Python) 로는 실행되지 않습니다.
pygbag 으로 웹용으로 변환한 결과물(`build/web`)을 정적 사이트로 올립니다.

저장소에 이 폴더를 올린 뒤 Render > New > **Static Site**:
- Build Command:      `pip install -r requirements.txt && python -m pygbag --build .`
- Publish Directory:  `build/web`
- Environment:        `PYTHON_VERSION` = `3.11.9`
- 폴더가 저장소의 하위 경로면 Root Directory 에 그 경로 입력
(`render.yaml` 을 저장소 루트에 두고 Blueprint 로 만들어도 같은 설정입니다.)

## 아이템 목록 갱신
1. 엑셀을 "CSV UTF-8(쉼표로 분리)" 로 저장해 `items.csv` 덮어쓰기
2. `python import_items.py items.csv` → `items_data.py` 재생성 (같이 커밋)
