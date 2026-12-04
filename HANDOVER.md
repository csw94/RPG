# HANDOVER — Chronicles of Pixel (v0.38.4)

다음 대화에서 바로 이어서 작업하기 위한 요약이다. 버전별 기능 설계와 과거 측정 기록은 `docs/HISTORY.md`(최신순)에 있다.

## 현재 상태
- **최신 릴리즈:** v0.38.4 (태그 `v0.38.4`)
  - 릴리즈: https://github.com/csw94/RPG/releases/tag/v0.38.4 , https://github.com/csw94/Star/releases/tag/v0.38.4 (같은 로컬 빌드 `ChroniclesOfPixel.exe`를 `gh`로 두 곳에 올림)
  - 로컬 EXE `dist\ChroniclesOfPixel.exe`도 같은 태그로 빌드함
  - 소스 저장소 `csw94/RPG`는 아직 공개(비공개 전환 보류). 배포용 공개 저장소 `csw94/Star`에는 README와 EXE 릴리즈만 있음. 절차는 CLAUDE.md 참고
- 테스트 633개 모두 통과: `.venv\Scripts\python.exe -m unittest discover -s tests`
- 최근 작업(2026-12-04): 순무 판매가 6G → 4G(v0.38.2), 2회차 보스별 배율 분리(v0.38.3), 1회차 바위 골렘 HP 260 → 230(v0.38.4)
- 2026-12-03에 시작한 5단계 업데이트(전투 연출, 요리 장면, 텃밭, 물고기 도감 보상, 피드백 반영)는 마지막 ⑤ 피드백 반영만 남음

## 남은 작업
- **사용자 플레이 피드백 반영(⑤)**: 사용자가 직접 플레이한 소감을 기다리는 중. 소감이 없으면 측정 가능한 부분(밸런스 시뮬)만 손봄
  - 확인 후보: 소리 음량·곡 분위기(`SFX_VOLUME`, `MUSIC_VOLUME`, `MUSIC`), 낚시 난이도(`FISH`의 `zone`/`speed`, `BITE_WINDOW`), 요리 드롭 확률(`DROP_CHANCE`), 템포(v0.38.1 값), 그래픽(주인공 색감, 집 크기·위치, 토미 연출 속도 `gameplay/intro.py`의 `RUN_SPEED`, `LEAD_SPEED`)
  - 요리 효과 수치는 그대로 두기로 함(2026-12-03 사용자 결정)
- **사용자 결정 대기**
  - `csw94/RPG` 비공개 전환은 보류 중. 사용자가 정확히 지시하기 전에는 공개 범위를 바꾸지 말 것(한 번 미리 바꿨다가 되돌린 적 있음)
  - 비공개로 바꾸면 RPG 릴리즈도 함께 숨겨짐. 그때는 CLAUDE.md 5번(두 곳 업로드)을 Star만 올리도록 고칠지 함께 확인할 것
- **선택 과제**
  - 시뮬레이터에 텃밭 작물과 도감 장신구 `dex_charm`(공격 +3·방어 +3)을 넣으면 실제 체감에 더 가까워짐
  - 다른 NPC나 필드에도 `PLACES`/`house_art` 방식이나 `input_locked` 연출 연결점을 재사용할 수 있음
  - README 274줄의 "버전 태그를 올리면 … EXE 빌드 → 릴리즈" 설명은 현재 절차(로컬 빌드 후 `gh`로 업로드)와 다름

## 확정된 설계 및 기술 규칙
- **아트**
  - 코드로 그리는 픽셀아트(설계안 A). 외부 이미지 에셋은 쓰지 않음
  - 원본 16px/타일을 2배로 키워 32px로 출력
  - 외곽선 색은 `PALETTE["outline"]`(54,40,46)
  - 캐릭터·소품은 `_outline()`으로 외곽선을 넣음. 반투명 그림자에는 넣지 않음
  - 적 그림은 `fit_sprite()`로 정수 배율로만 키움(비율 유지)
  - 무작위 배치(장식, 바닥 변형, 나무 종류)는 줄무늬가 생기지 않도록 `tile_noise(x, y, seed)`로 함
- **마을**(`VillageScene`)
  - 집 6채의 위치는 `PLACES`(그림 기준 타일) 한 곳에서만 정함. `house_plot(key)`이 벽 영역 `(x, y, w, h)`와 문 타일을 계산하고, `BUILDINGS`·`DISTRICT`·`HOUSE_EXITS`·`QUEST_HOUSE_DOOR`·`KNIGHT_HOUSE_DOOR`가 모두 여기서 나옴
  - 집을 옮기면 `road_tiles()`(절대 좌표)의 길도 함께 고치고, 문 좌표가 바뀌면 `save_migration`에 맵 구조 단계를 추가할 것
  - 좌표는 숫자로 직접 쓰지 말고 상수를 씀: `START`, `HOUSE_EXITS`, `SHRINE_RETURN`, `SHRINE_SPAWN`, `FIELD_GATES`
  - 건물 사이에는 걸어갈 수 있는 통로를 2칸 이상 둠. 현재 오두막↔촌장 집 x 7~10, 촌장 집↔가렌 거처 x 20~22이고, `test_map_size`가 검사함
  - `CORE_OFFSET=(3,2)`는 이제 촌장 집, 로건 노점, 분수, 광장 나무(`core_trees`)를 그릴 때만 씀
  - 고정 배경은 `_paint_static()`으로 한 번만 그려 캐시
- **필드**
  - 데이터는 `gameplay/world_data.py`의 `FIELD_ROUTES`(52×31)
  - 마을로 돌아오는 위치는 `return_village`
  - 연못·용암·바위 무더기는 `FieldScene._blob()`으로 불규칙한 모양을 만듦
  - 남쪽 화산 필드는 위에서 아래로 내려가는 구조임. 마을 문이 맨 위 (16,1), 불꽃 신전이 맨 아래 (29,27). `test_south_field_runs_downhill_from_the_village`가 검사함
- **실내**(`HouseInteriorScene`)
  - 바닥 범위는 `ROOM = (5, 3, 19, 13)`, 뒷벽 면은 1~2행
  - 벽에 붙는 가구는 2타일 높이로 그리고, 바닥 쪽 칸만 충돌(`solid_tiles`)
  - 테스트에 묶인 실내 좌표: 마르타 (7,6), 가렌·촌장 (12,6), 문 (12,14), 시작 (12,12), 나가기 칸 (12,13)
- **던전**
  - 크기 25×16은 손으로 짠 미로 구조라 그대로 유지
  - 타일 결정은 `floor_tile()`, `wall_tile()`(아래가 바닥이면 앞면), `dungeon_decals()`
- **릴리즈**: CLAUDE.md 절차를 따름. `gh`는 `C:\Program Files\GitHub CLI\gh.exe`에 설치됨. 릴리즈 확인은 `gh`로 할 것

## 밸런스 기준
- 숫자는 `tools/balance_sim.py`로 시뮬레이션해서 정함
  - 실행: `.venv\Scripts\python.exe toolsalance_sim.py [지역당 전투 수] [반복 횟수] [--basic] [--plus] [--cook]`. 한글이 깨지면 `PYTHONIOENCODING=utf-8`
  - `--plus`는 2회차까지, `--cook`은 낚시·드롭 재료로 보스 직전 요리까지 시뮬. 텃밭 작물과 `dex_charm`은 시뮬에 없음
- 목표: 필드 전투 3~4턴, 보스전 10~15턴. 지역당 4번 싸우면 보스 승률 약 85%, 5번 이상이면 거의 100%
- 현재 보스 HP(1회차): 하피 160, 바위 골렘 230, 빙결 리자드킹 290, 화염 리자드맨 360, 흑기사 말포스 720 (`gameplay/enemies.py`)
- 회차 배율(`gameplay/new_game_plus.py`): 회차마다 `CYCLE_STEP` 적 HP +160%, 받는 피해 +60%, 골드·경험치 +30%
  - 보스는 `BOSS_CYCLE_STEP`가 HP·피해 증가분을 대신함: 바람 4.0/1.6, 대지 3.0/1.4, 얼음 4.6/1.5, 화염 2.4/1.2, 최종 0.4/1.2
  - 적용: `difficulty_of(field, enemy_id)`, `BattleEngine`이 적 id를 넘김. 골드 계산(`field_scene`)은 보스 구분 없이 `difficulty_of(field)`
- 최근 측정(200회, 2026-12-04, v0.38.4)

  | 조건 | 바람 | 대지 | 얼음 | 화염 | 최종 | 사망/판 |
  |---|---|---|---|---|---|---|
  | 1회차 4전투 | 100% 12턴 | 92% 13.5턴 | 96% 14턴 | 96% 13턴 | 96% 14턴 | 0.44 |
  | 1회차 4전투+요리 | 100% | 98% | 100% | 100% | 100% | 0.01 |
  | 1회차 5전투 | 100% | 100% | 100% | 100% | 100% | 0.00 |
  | 2회차 4전투 | 98% 10턴 | 96% 12.5턴 | 96% 10턴 | 95% 13턴 | 92% 15턴 | — |

## 핵심 파일
| 파일 | 내용 |
|---|---|
| `utils/pixel_art.py` | 바깥 타일·소품, 캐릭터·적, 던전 타일, `tile_noise`, `fit_sprite` |
| `gameplay/combat.py` | 전투 규칙 `BattleEngine`(이벤트 반환), 스킬, 레벨업, 최종 보스 페이즈 |
| `gameplay/save_migration.py` | 예전 세이브의 좌표를 현재 맵 구조로 변환 |
| `utils/audio.py` | 코드로 만든 효과음과 배경음악, `music_for` |
| `scenes/status_scene.py` | 상태 화면(I/Tab) |
| `scenes/settings_scene.py` / `scenes/help_scene.py` | 설정 화면(O) / 조작법 화면 |
| `utils/display.py` / `utils/user_settings.py` | 창 크기 확대와 마우스 좌표 변환 / 설정 파일 |
| `tools/balance_sim.py` | 전투 밸런스 시뮬레이터 |
| `tools/release_notes.py` / `.github/workflows/ci.yml` | 릴리즈 노트 추출 / 푸시할 때 도는 테스트 CI(릴리즈 빌드 워크플로는 없음) |
| `utils/house_art.py` | 마을 집 부품 조합 `HOUSE_STYLES`, `paint_house()` |
| `gameplay/intro.py` | 새 게임 시작 연출 `ChiefCallIntro`(토미의 안내) |
| `db/save_manager.py` | 세이브 슬롯 저장·불러오기·삭제(`delete`) |
| `gameplay/objectives.py` | 다음 목표 안내 |
| `gameplay/quests.py` / `gameplay/records.py` | 마을 부탁 데이터 / 플레이 시간 표시와 세이브 슬롯 요약 |
| `gameplay/difficulty.py` | 난이도 배율 |
| `scenes/smithy_scene.py` / `scenes/library_scene.py` / `scenes/confirm_scene.py` | 대장간 / 도서관 / 예·아니오 확인 창 |
| `gameplay/library.py` / `gameplay/new_game_plus.py` / `gameplay/achievements.py` | 도서관 책 / 회차 플레이(`CYCLE_STEP`, 보스별 `BOSS_CYCLE_STEP`) / 업적 |
| `gameplay/fishing.py` / `gameplay/contest.py` / `gameplay/fish_dex.py` | 낚시 규칙 / 낚시 대회 / 물고기 도감 보상 |
| `gameplay/cooking.py` / `gameplay/ingredients.py` / `gameplay/garden.py` | 요리·레시피 해금 / 적 재료 / 텃밭 작물(`CROPS`) |
| `gameplay/daytime.py` | 낮·밤과 날씨 |
| `utils/interior_art.py` | 실내 스프라이트. `interior_sprite(name, scale=2)`, 러그는 `rug_<색>_<w>x<h>` 형식 |
| `utils/ui.py` | 공용 UI: 프레임, 막대, 버튼, 판자 띠 |
| `utils/battle_art.py` | 전투 배경 `backdrop(kind)`, 발판 위치 상수 |
| `utils/title_art.py` | 타이틀 배경 `backdrop()`과 애니메이션 `draw_overlay(surface, clock)` |
| `scenes/field_scene.py` | 필드 공통 로직: 테마, 장식, `_blob`, HUD, 대화창 |
| `scenes/village_scene.py` | 마을 레이아웃(`PLACES`, `house_plot`, `road_tiles`), 정적 레이어 캐시, 시작 연출 그리기 |
| `scenes/house_scene.py` | `LAYOUTS`, `ROOM`, `solid_tiles()` |
| `scenes/dungeon_scene.py` | 던전 레이아웃과 타일 그리기 |
| `scenes/battle_scene.py` | `backdrop_kind()`, 전투 그리기 |
| `gameplay/world_data.py` / `gameplay/enemies.py` | 필드 데이터 / 적 데이터(스프라이트 이름, 표시 크기) |
| `tests/` | `test_pixel_art`, `test_interiors`, `test_field_art`, `test_ui`, `test_map_size`, `test_dungeon_battle_art`, `test_title_art`, `test_house_art`, `test_village_layout`, `test_intro`, `test_save_delete` 및 기존 테스트 |

## 주의사항
- 화면 확인은 `main.Game()._create_world(state)`로 장면을 만들어 렌더링한다. `new_game()`은 세이브를 덮어쓰니 쓰지 않는다.
  - 대화를 끝까지 넘기는 스크립트에서는 `game.save_game = lambda *a, **k: None`으로 저장을 막는다. 시작 연출처럼 대화가 끝날 때 저장하는 경우가 있다.
  - 세이브 관련 테스트와 스크립트는 임시 DB(`SaveManager(임시경로)`)를 쓴다. 윈도우에서는 SQLite 파일이 열려 있어 `TemporaryDirectory(ignore_cleanup_errors=True)`가 필요하다.
- GitHub CLI는 `C:\Program Files\GitHub CLI\gh.exe`(`csw94`로 로그인됨). 사용자에게 `!` 명령을 안내할 때는 bash 문법(`"/c/Program Files/GitHub CLI/gh.exe" ...`)으로 적는다.
- 푸시가 `Internal Server Error`로 거부되면 잠시 뒤 다시 시도한다(일시적인 GitHub 오류).
- 풀(`grass_*`)과 나무 그림은 마을·필드·제단 공터가 같이 쓴다. 바꾸면 세 화면을 모두 확인해야 한다.
- 실행 확인용으로 EXE를 띄운 뒤에는 `Get-Process ChroniclesOfPixel`로 남은 프로세스까지 모두 종료한다. 단일 파일 빌드라 자식 프로세스가 따로 남는다.
- git 명령에는 `-c safe.directory=C:/Users/dongb/IdeaProjects/RPG`를 붙이고, 작성자는 `Codex <codex@openai.com>`로 한다.

## 릴리즈 기록
- **v0.38.4:** 1회차 대지 제단 보스 바위 골렘 HP 260 → 230(보스전 약 15턴 → 13턴, 승률 상향). 2회차 체감은 그대로 유지
- **v0.38.3:** 2회차 보스 밸런스 조정(제단 보스 4종을 더 단단하게 해 10~14턴 싸움으로, 최종 보스는 HP를 줄이고 공격을 올려 25턴 → 15턴)
- **v0.38.2:** 텃밭 순무 판매가 6G → 4G(하루 수익 조정)
- **v0.38.1:** 템포 개선(전투 연출 30% 단축, 요리 장면 2.6초, 낚시 던지기·입질·다시 던지기 단축, 잡은 물고기 카드 1.5초, 걷기·대화 글자 속도 상향)
- **v0.38.0:** 전투 연출 강화(타격·마법 효과, 화면 흔들림, HP 잔상 바, 시간대별 하늘), 요리 조리 장면과 요리별 접시, 미라의 텃밭(심기·물 주기·★ 품질 수확, 미라의 부탁 3개, 텃밭 요리 3종), 물고기 도감 장소별 보상·비늘 부적·여관 트로피 벽, 업적 26개
- **v0.37.0:** 낚싯대 던지는 모션(젖히고 휘두르기, 찌가 날아가 퐁), 성공·실패 후 자동으로 다시 던지기(스페이스로 바로 던지기), 물고기 그림자·튀어 오르는 물고기·새 떼·잠자리·양동이 속 물고기 추가
- **v0.36.0:** 낚시 화면 그래픽 개편(시간대·날씨별 하늘과 풍경, 휘는 낚싯대와 처지는 줄, 물보라·물고기 그림자, 튀어 오르는 물고기, 희귀도 별과 NEW 배지)
- **v0.35.0:** 새 업적 4종(명인의 제자, 밤낚시꾼, 대회 단골, 일주일 모험가), 업적 23개
- **v0.34.0:** 마을 주민 일과(밤에는 로건 노점·대장간·도서관·물약 상점이 닫히고 여관만 엶, 토미 귀가, 브람·주민 밤 대사)
- **v0.33.0:** 낮·밤과 날씨(걷기·전투·낚시로 시간이 흐름, 여관에서 아침까지), 밤 전용 물고기 2종과 요리 2종, 비 오는 날 입질 증가
- **v0.32.0:** 낚시 대회 중 실시간 순위판(라이벌도 한 번씩 던지고 점수·방금 낚은 물고기 표시)
- **v0.31.0:** 브람의 낚시 대회(참가비 20G, 5번 던져 라이벌 3명과 순위 경쟁, 등수별 상품·첫 우승 보너스), 업적 연못의 챔피언
- **v0.30.0:** 연못가 낚시꾼 브람의 연속 부탁 3개(붕어·금빛 잉어 건네기, 물고기 6종), 보상 장신구 명인의 찌(낚시 초록 칸 +40%)
- **v0.29.0:** 레시피 해금 추가(필요한 생선·재료를 모두 한 번씩 얻으면 새 요리 공개, 잠긴 요리는 ???와 힌트 표시)
- **v0.28.0:** 도감에 적이 떨어뜨리는 요리 재료 표시(처치한 적만 공개)
- **v0.27.0:** 적이 요리 재료 8종을 떨어뜨림, 특수 효과 재료 요리 8종(전투 시작 회복·승리 MP·상태이상 면역·골드 증가), 부엌 탭, 가방 요리 재료 칸, 로건이 재료도 사 줌
- **v0.26.0:** 요리 추가(여관 로사의 부엌, 생선 요리 9종, 다음 몇 번의 전투 동안 능력치 상승), 로건이 물고기를 팔기 전에 물어봄, 업적 화면 겹침 수정, 요리 업적 추가
- **v0.25.0:** 낚시 추가(물고기 9종, 입질·바늘 멈추기 미니게임, 로건에게 판매), 상태 화면 낚시 페이지, 낚시 업적 2개
- **v0.24.0:** 주인공 새 디자인(갑옷마다 옷 색 변화), 집마다 다른 모습(부품 조합), 비대칭 마을 배치, 새 게임 시작 연출(토미의 길 안내), 타이틀에서 세이브 삭제
- **v0.23.0:** 여관·대장간·도서관·물약 상점 실내 추가(주인이 안에서 기다림), 밸런스 시뮬레이터에 강화·마나 물약·2회차 반영, 회차 난이도 상향
- **v0.22.0:** 가방 페이지(B 키). 필드에서 물약 사용, 어디서든 장비 교체, 장신구 해제, 아이템 상세 정보
- **v0.21.0:** 마을 확장(44×30), 여관·대장간 강화·도서관·물약 상점, 전투 아이템 메뉴와 새 소모품, 새 주민 5명과 부탁 4개
- **v0.20.0:** 업적 14개(달성 알림과 상태 화면 업적 페이지), 엔딩 후 회차 플레이(새 여정), 대화 글자 속도 설정과 Enter·Z 행동 키
- **v0.19.0:** 난이도 선택(쉬움·보통·어려움, 모험 중 변경 가능), 상태 화면의 몬스터·장비 도감, 1분마다 자동 저장과 창을 닫을 때 저장
- **v0.18.0:** 플레이 시간과 전투 기록(세이브 슬롯과 엔딩 화면에 표시), 마을 부탁 데이터를 한 곳으로 정리
- **v0.17.0:** 서리 고원 사냥꾼 하른과 부탁(얼음 심장), 빙결 대비 장비와 제단 3·4곳 정화 단계의 상품, Lv.10 별빛 폭풍·Lv.12 성스러운 기도, 별빛 심연 난이도 재조정
- **v0.16.0:** 새 지역 「서리 고원」과 네 번째 제단 「얼음 제단」(제단 두 곳을 정화하면 열림), 새 적 4종과 빙결 상태이상, 인장 4개 기준으로 이야기 확장, 불꽃·최종 보스 밸런스 조정
- **v0.15.0:** 엔딩 후 도전 던전 「별빛 심연」(3층, 숨겨진 보스와 전용 장신구), 상태 화면의 지도 페이지와 다음 목표 안내, 마을 부탁 3개 추가(전용 장신구 보상), CI 자동 테스트와 릴리즈 노트 자동화
- **v0.14.1:** 북쪽 제단에서 주인공이 제단·기둥에 가려지던 문제 수정(깊이 순서로 그리기)
- **v0.14.0:** 장비 다양화. 속성 무기 3종, 방어구 2종, 장신구 칸과 장신구 4종, 탭으로 나뉜 상점, 제단 진행도에 따라 늘어나는 상품
- **v0.13.0:** 타이틀의 조작법 화면, 설정 화면(음량·화면 크기·전체 화면), README 갱신
- **v0.12.0:** 패배 후 다시 도전 선택지, 최종 보스 2페이즈(연출·전용 곡 포함)
- **v0.11.0:** 침대 휴식, 상태 화면(I/Tab), 코드로 만든 효과음과 배경음악(M으로 음소거)
- **v0.10.0:** 전투 밸런스를 다시 조정함. 제단 보너스는 고유 효과만 남김, 승리 시 MP +2, 던전별 적 구성, 보스 강화. `tools/balance_sim.py` 추가
- **v0.9.2:** 예전 세이브의 위치를 현재 맵에 맞게 자동 보정. 세이브에 `layout_version`을 저장함
- **v0.9.1:** 상점 테두리를 나무 프레임으로 통일. 남쪽 화산 필드를 위에서 아래로 내려가는 구조로 뒤집음
- **v0.9.0:** 주인공 방향별 4프레임 걷기, NPC 숨쉬기·눈 깜빡임, 적 대기 동작(`docs/HISTORY.md` 참고)
- **v0.8.0:** 전투 개편. 스킬, 속성, 상태이상, 경험치와 레벨업, 지역별 적 8종, 전투 연출(`docs/HISTORY.md` 참고)
- **v0.7.2:** 타이틀 화면을 "밤의 오크밸리" 장면으로 바꿈(`utils/title_art.py`). 별·반딧불이 애니메이션, 나무 판자 하단 띠 포함
- **v0.7.1:** 마을 건물 사이에 걸어갈 수 있는 통로를 확보함(오두막↔촌장 집 3칸, 촌장 집↔잡화점 2칸)
- **v0.7.0:** 그래픽 전면 개편, UI, 맵 30% 확장, 던전·전투 톤 통일(`docs/HISTORY.md`의 "완료된 작업" 참고)
