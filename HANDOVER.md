# HANDOVER — Chronicles of Pixel (v0.38.4)

## 현재 상태
- **최신 릴리즈:** v0.38.4 (태그 `v0.38.4`)
  - 릴리즈: https://github.com/csw94/RPG/releases/tag/v0.38.4 , https://github.com/csw94/Star/releases/tag/v0.38.4 (같은 로컬 빌드 `ChroniclesOfPixel.exe`를 `gh`로 두 곳에 올림)
  - 소스 저장소 `csw94/RPG`는 아직 공개(비공개 전환 보류). 배포용 공개 저장소 `csw94/Star`에는 README와 EXE 릴리즈만 있음. 절차는 CLAUDE.md 참고
  - 로컬 EXE `dist\ChroniclesOfPixel.exe`도 같은 태그로 빌드함
- 테스트 631개 모두 통과: `.venv\Scripts\python.exe -m unittest discover -s tests`

## 진행 중: 다음 업데이트 5단계 (2026-12-03 사용자 지시 "하나씩 다해줘")
- 순서: ① 전투 연출 강화(완료) → ② 요리 화면 연출(완료) → ③ 마을 텃밭(완료) → ④ 물고기 도감 보상(완료) → v0.38.0 릴리즈 → ⑤ 피드백 반영(순무 판매가 6→4G는 v0.38.2로 릴리즈. 나머지는 사용자 플레이 소감 대기)
- 사용자 결정
  - ③ 텃밭: **텃밭+부탁·품질** 방식. 물 주기 필요(비 오는 날 자동), 작물 품질 별 1~3, NPC 부탁·업적 포함
  - ④ 도감: **완성 보상+트로피**. 장소별 물고기를 다 모으면 골드·장신구 보상과 업적, 희귀 물고기(별 3)를 처음 잡으면 집 벽에 트로피
  - ⑤ 피드백: 사용자가 직접 플레이한 피드백이 필요. 없으면 측정 가능한 부분(밸런스 시뮬)만

## 템포 올리기 (v0.38.1, 사용자 피드백 "조금 더 스피디해도 될 것 같아")
- 전투: `battle_scene.PACE=0.7`로 `EVENT_TIME` 전체 단축, HP 잔상 대기 0.3→0.2초·흐르는 속도 1.2→1.8, `battle_fx.DURATION` ×0.8
- 요리 장면: `DROP_END, POOF_AT, REVEAL_AT, COOK_TIME` = 0.75, 1.1, 1.3, 2.6 (전 4.2초)
- 낚시: `CAST_TIME` 0.8→0.6, `CATCH_HOLD` 2.45→2.3, `ESCAPE_HOLD` 1.4→0.9, `JUMP_TIME` 0.6→0.45, `CARD_END` 2.0→1.95(물고기 카드 1.5초, 사용자 요청), 입질 대기 `WAIT_RANGE` (1.2, 3.6)→(0.9, 2.6)
- 이동 `WALK_SPEED` 4.6→5.4, 대화 글자 속도 `TEXT_SPEEDS` 보통 40→60(느림 24, 빠름 120)

## 물고기 도감 보상·트로피 (v0.38.0)
- 규칙 `gameplay/fish_dex.py`: 물가 4곳(`AREAS`: 마을 연못 60G, 숲길 냇물 120G, 협곡 연못 120G, 서리 호수 150G). 그곳 물고기(밤 물고기 포함)를 다 낚으면 한 번 보상. 4곳 다 끝내면 200G + 장신구 `dex_charm`(초록 칸 20%↑·공격 +3·방어 +3)
- `claim(field)`은 낚시 성공(`FishingScene.settle`)마다 호출. 받은 페이지는 `dex_claimed`에 저장, NG+로도 넘김(`fish_log`도 넘어가므로 중복 지급 방지)
- 트로피: 별 3 물고기 4종(`TROPHY_FISH`) 첫 낚시 때 여관 「졸린 곰」 안쪽 벽에 액자. 주인공 집이 없어서 주인공이 묵는 여관으로 정함. 저장값 없이 `fish_log`로 그림. `TROPHY_SPOT`(12, 3)에서 위를 보고 Space로 확인
- 업적 `area_angler`(업적 26개). 상태 화면 낚시 쪽에 도감 진행 줄. 낚시 메시지가 길면 두 줄로 줄여 그림(`_draw_message`)
- 테스트: `test_fish_dex`(10개)

## 미라의 텃밭 (v0.38.0)
- 규칙 `gameplay/garden.py`(그림 없음)
  - 작물 `CROPS` 3종: 순무(1일·씨앗 5G·4G), 당근(2일·10G·14G), 별딸기(3일·25G·35G)
  - 밭 `PLOTS` 6칸 = 마을 `GARDEN`(미라 물약 상점 옆) 왼쪽 3×2. 각 칸 `{"crop", "growth", "missed", "watered"}`
  - `water`: 자라는 칸 전체에 한 번에 물(하루 한 번). 비 오는 날은 자동
  - `end_day`: 자정에 `daytime.advance`가 날씨를 바꾸기 전에 호출. 물 준(또는 비 온) 날은 +1 성장, 아니면 `missed`+1. 다 자란 작물은 그대로 기다림
  - 품질 `stars`: 안 거름 ★★★, 1번 ★★, 그 이상 ★. **별 수만큼 수확**(+ 장신구 `harvest_bonus`)
  - 저장: `garden`, `crop_bag`(작물 가방), `crop_log`(작물별 최고 별). NG+는 `crop_log`만 넘김
- 마을: 밭을 바라보고 Space → 빈 칸이면 `GardenScene`(씨앗 고르기, 심을 때 씨앗값), 다 자랐으면 수확, 아니면 물 주기. `_draw_garden`이 흙(젖음/마름)·단계·다 자람 반짝임·목마르면 물방울 하나
- 미라의 부탁 `GARDEN_CHAIN`: 순무 3개 납품(`crop`) → ★★★ 당근 보여 주기 → ★★★ 별딸기 보여 주기(`crop_show`/`stars`). 마지막 보상 장신구 `green_thumb` 초록 손 장갑(수확 +1·방어 +2). 미라는 아직 받지 않은 부탁이나 보고할 부탁이 있으면 가게보다 먼저 말함
- 쓰임: 로건 판매(`garden.sale_value`), 로사의 「텃밭 요리」 탭(`turnip_pickle`, `carrot_soup`, `berry_tart`, 레시피 22개), 가방 화면 음식 칸, 업적 `first_harvest`·`master_gardener`(업적 25개)
- 부탁이 17개가 되어 상태 화면 부탁 목록을 3열×6줄로 바꿈
- 그림 `utils/garden_art.py`(`draw_crop`, `plot_tile`, 반짝임, 물방울)
- 테스트: `test_garden`(29개). 부탁 개수 테스트 14→17로 고침

## 요리 화면 연출 (v0.38.0)
- 새 모듈 `utils/dish_art.py`: `draw_dish`(요리 19종 모두 접시/그릇 그림, `STYLE`로 조림·구이·튀김·국·꼬치·정찬·스테이크·디저트·볶음밥·스튜 구분, `SAUCE` 국물색, `GARNISH` 장식), `draw_cloche`(모르는 요리), `draw_stove`(화덕·불·냄비·거품·김, `boil` 0~1, 0.8 넘으면 뚜껑 들썩, 냄비 입구 좌표 반환)
- `CookingScene`
  - 오른쪽 아래 조리대(`_draw_counter`): 화덕과 고른 요리 접시(모르면 뚜껑, 숙박은 베개). 가방 생선·재료 수는 헤더로, "새 요리를 먹으면…" 안내는 식사 중일 때만 상세 카드 안에
  - 주문 성공 시 `show` 연출: 재료가 냄비로 날아듦(`DROP_END`) → 끓음 → 김 펑(`POOF_AT`) → 완성 요리와 빛줄기(`REVEAL_AT`) → `COOK_TIME`(4.2초)에 자동 종료. Enter/클릭은 완성 화면으로 건너뛰기, 한 번 더 누르면 닫힘. 연출 중 방향키 무시, ESC는 부엌 나가기(예전과 같음)
- 테스트: `test_cooking_art`(10개)

## 전투 연출 강화 (v0.38.0)
- 새 모듈 `utils/battle_fx.py`: `Effects`(시간 제한 효과 + 파편 입자). 베기(`slash`), 속성 폭발(`fire`/`wind`/`earth`/`light`/`dark`), 할퀴기(`claw`), 타격 별(`impact`), 회복·가드·상태이상(`poison`/`burn`/`stun`)·레벨업·스킬 마법진(`charge`)·회피(`miss`), 격파 조각(`shatter`). `popup_scale`(숫자가 크게 튀어나왔다 줄어듦), `draw_ambient`(장소별 나뭇잎·눈·불티·먼지·반딧불, 비)
- `BattleScene`
  - 주인공이 오른쪽(적)을 봄(`hero_image`), 숨쉬기 흔들림
  - `_effects`가 이벤트마다 효과 추가. 치명타·약점은 `quake`(화면 흔들림)와 큰 숫자
  - 주인공 피격 시 `hurt_flash`(붉게 깜빡)
  - HP 바 잔상: `trail`/`trail_wait`(0.3초 뒤 줄어듦). 주인공 HP 바도 재생에 맞춰 줄어듦(`shown_hero_hp`, 예전엔 라운드 시작 때 한 번에 줄었음)
  - 격파: `defeat_clock`으로 적이 하얗게 사라지며 가라앉음
  - 배경: `battle_art.backdrop(kind, phase)` 야외는 저녁·밤 색(밤에는 별), 던전은 그대로. 장면은 `phase`, `raining` 보관
- 테스트: `test_battle_fx`(15개)

## 던지기 모션·자동 재투척 (v0.37.0)
- 던지기: `FishingScene.cast()`가 `casting`을 켜고 `CAST_TIME`(0.8초) 동안 낚싯대를 뒤로 젖혔다 휘두름(`fishing_art.cast_angle`, `WIND_UP`/`RELEASE`), 찌가 포물선으로 날아감(`cast_float_pos`), 착수 시 물보라
  - 던지는 동안 라운드 시계는 멈춤. 스페이스는 무시(성급함 처리 안 함), ESC는 됨. 남은 dt는 라운드로 넘김
  - 효과음 `cast`(휘두름), `plop`(착수) 추가(`utils/audio.py`)
- 자동 재투척: 결과 정산 후 잡으면 `CATCH_HOLD`(2.45초: 점프 → 카드 `CARD_END`까지 → 양동이로/대회는 물로), 놓치면 `ESCAPE_HOLD`(1.4초) 뒤 `cast()`. 스페이스로 바로 던지기 가능. 대회 결과가 뜨면 멈춤
- 그래픽 추가: 물속 헤엄치는 그림자 2마리, 가끔 멀리서 튀어 오르는 물고기, 낮·저녁 새 떼, 낮 잠자리, 양동이 속 물고기 꼬리(가방 3마리당 1개, 최대 3), 릴 감을 때 줄 떨림, 던질 때 주인공 몸 기울임
- 테스트: `test_fishing_cast`(11개), 전체 567개 통과

## 낚시 그래픽 개편 (v0.36.0)
- 새 모듈 `utils/fishing_art.py`. 게임 규칙은 그대로, 그림만 바뀜
  - `backdrop(world, phase, rain)`: 하늘 그라데이션, 해·노을·달과 별, 산(북쪽은 눈 덮인 봉우리), 건너편 숲(동쪽·북쪽은 침엽수), 물 그라데이션과 숲 반사, 연잎, 얼음 구멍, 물가(흙 단면·돌·풀·꽃·양동이). 장소·시간대·날씨별로 한 번만 그려 캐시. 낮 색으로 그린 뒤 `LIGHT`를 곱해 저녁·밤을 만듦
  - 매 프레임: 구름, 반짝이는 별, 해/달빛 물길, 반딧불(맑은 밤), 흔들리는 갈대, 빗방울 파문·눈송이
  - 낚싯대가 상태별로 휨(`ROD_BEND`), 낚싯줄이 처짐(`LINE_SAG`), 반쯤 잠긴 찌와 파문, 입질 물보라, 릴 감을 때 물속 물고기 그림자, 나무 테두리 타이밍 바(초록 칸 안이면 빛남)
  - 잡으면 물고기가 `JUMP_TIME`(0.6초) 동안 튀어 오른 뒤 카드: 빛줄기, 희귀도 별 1~3개(`rarity`, 입질 가중치 기준), 처음 잡은 물고기는 NEW 배지
  - 놓치면 줄이 끊겨 처진 끝만 남음
- `FishingScene.anim`: 상태가 바뀐 뒤 흐른 시간(물보라·점프 연출용). "가방 속 물고기" 표시는 작은 양피지 칸으로 옮김(밤에도 보임), 해·달은 x=560
- 테스트: `test_fishing_art`(12개), 전체 556개 통과

## 새 시스템 업적 (v0.35.0)
- `gameplay/achievements.py`에 4종 추가(총 23개): `angler_apprentice` 명인의 제자(`ANGLER_CHAIN` 모두 완료), `night_angler` 밤낚시꾼(`FISH`의 `night` 물고기 모두 `fish_log`에), `contest_regular` 대회 단골(`contest_wins` ≥ 3), `week_adventurer` 일주일 모험가(`day` ≥ 7)
- 업적 화면은 `achievement_cells`가 줄 높이를 자동으로 줄임(23개 → 8줄, 칸 높이 46)
- 테스트: `test_new_achievements`

## 마을 주민 일과 (v0.34.0)
- 사용자가 "알아서 진행"을 맡김 → 낮·밤을 마을 생활에 잇는 작은 범위로 정함
- 밤(`daytime.is_night`, 20~6시)
  - 문 닫음: `daytime.CLOSED_AT_NIGHT`(대장간·도서관·물약 상점). 문 앞에서 SPACE → "문이 잠겨 있다" 안내. 여관은 항상 열림
  - 로건: 노점에서 사라지고(`draw`의 people), 말을 걸면 팻말 안내(상점·생선 판매 불가)
  - 토미: `_residents()`에서 빠짐. `update`가 매 프레임 `solid_npcs`에서 토미 위치를 넣고 뺌(보이지 않는데 막히는 일 없음)
  - 브람: 보고할 부탁이 없으면 `night_lines`(밤 물고기 힌트) 후 `angler_contest` 액션으로 대회 제안. 부탁 보고는 밤에도 그대로
  - 광장 주민: 늑대 부탁을 끝낸 뒤 밤에는 `VILLAGER_NIGHT` 대사
- 막힘 방지: 이야기·부탁 보고는 시간 제한 없음. 밤에 상점이 필요하면 여관에서 자면 아침 7시
- 테스트: `test_village_schedule`

## 정리·점검 (2026-12-03, 게임 동작 변화 없음 → 릴리즈 안 함)
- 정리: `gameplay/equipment.py`의 중복 `CONSUMABLES` 블록 삭제, 쓰지 않는 import 10개 삭제(base_scene, house_scene, balance_sim, audio, 테스트 3개)
- 저장 점검: 세이브는 상태 전체를 JSON으로 저장(키 화이트리스트 없음). `test_save_roundtrip` 추가
  - 최근 시스템(낚시·요리·재료·대회·낮밤·명인의 찌·브람 부탁)이 저장 → 불러오기 후 그대로인지, 옛 세이브(v0.24 이전 형태)가 기본값으로 열리는지, 잘못된 값(없는 날씨·물고기, 24시 넘는 시간)이 정리되는지, 새 여정이 기록은 넘기고 날짜는 초기화하는지 확인
- 밸런스 재측정(200회): 결과가 이전과 똑같음. 낮·밤과 날씨는 전투에 영향 없음
  - 1회차 지역당 4전투: 대지 80% · 얼음 94% · 화염 90% · 최종 90%, 사망 0.47 / 요리 포함 96 · 99 · 98 · 99%, 사망 0.10
  - 1회차 지역당 5전투: 전 보스 100%
  - 2회차(`--plus`): 4전투 최종 82%, 5전투 100%. 과거 기록 "약 75%"는 4전투 기준이었음(v0.23.0부터 같은 값 확인)

## 낮·밤과 날씨 (v0.33.0)
- 설계: 설계안 C(걸음·전투 기준으로 시간이 흐름) + 영향 범위 "연출 + 가벼운 효과"(사용자 선택). 적·전투는 변화 없음
- 규칙: `gameplay/daytime.py`
  - 상태: `field.hour`(0~24 실수), `field.day`, `field.weather`("clear"/"rain"). 저장됨, 새 여정에는 안 넘어감(CARRIED에 없음)
  - 바깥(`OUTDOORS`: village, field, 4개 필드 길)에서만 흐름. 걸은 타일 × `HOURS_PER_TILE`(0.02), 필드 조우 전투 `HOURS_PER_BATTLE`(0.3), 낚시 한 번 `HOURS_PER_CAST`(0.15)
  - 하루 ≈ 걷기 3분 반 + 전투 20번, 실제 플레이 약 12분. 밤(20~6시)은 약 5분
  - 구간 `phase`: 낮 6~17, 저녁 17~20, 밤 20~6. 자정을 넘을 때마다 `day` +1, 날씨 새로 뽑음(비 35%)
  - 여관 휴식 `rest_at_inn` → `sleep_until_morning`: 다음 날 7시(이미 자정을 넘겼으면 그날 7시)
- 효과: 밤 전용 물고기 `FISH[...]["night"]`(달빛 뱀장어 village/field, 등불 미꾸라지 field_east/field_north) + 요리 `moon_eel_grill`, `loach_soup`. `fish_pool(world, night)`, `pick_fish(..., night, rain)`
  - 비: 입질 대기 ×`RAIN_WAIT`(0.6), 희귀어(weight < 15) 가중치 ×`RAIN_RARE_WEIGHT`(1.6)
  - 레시피 힌트에 "밤에만 낚이는 물고기"
  - 낚시 대회 라이벌 점수는 여전히 낮 연못 기준(`pick_fish(POND)` 기본값)
- 화면: `FieldScene._draw_sky`(필드·마을 공통). 저녁 주황 막, 밤 어둠 + 주인공 주변 부드러운 빛, 비(서리 고원은 눈) 입자, 왼쪽 위 시계 알약. 낚시 화면도 하늘·물 색이 시간에 따라 어두워지고 비/눈이 내림
- 레이아웃: 낚시 도감은 10종 이상이면 4열(`fishing_cells`), 주방 목록 `ROW_PITCH` 34
- 업적 "물고기 박사"(모든 물고기)는 이제 밤 물고기 2종까지 필요(이미 받은 세이브는 유지)
- 테스트: `test_daytime`

## 낚시 대회 (v0.31.0)
- 설계: 설계안 C(라이벌 순위, 사용자 선택). 규칙은 `gameplay/contest.py`
  - 참가비 `ENTRY_FEE` 20G, 찌 `CASTS` 5번, 점수는 낚은 물고기 값의 합. 물고기는 놓아줌(가방·도감에 안 들어감)
  - 라이벌 `RIVALS`: 토미(0.45)·로건(0.7)·하른(0.95). `rival_score`는 마을 연못 물고기를 `catch_chance × skill`로 낚는 시뮬레이션. 동점은 주인공 승
  - 상품 `PRIZES` 1등 60G / 2등 30G / 3등 10G, 첫 우승 `FIRST_WIN_BONUS` 고급 회복약 2
  - 측정(5000회): 안정적인 플레이어 1등 51%·2등 34%·3등 13%·4등 2%. 대회당 평균 +약 22G(참가비 제외)라 돈벌이 수단이 되지 않음
- 진입: `VillageScene._interact_angler` → 보고할 부탁이 있거나 첫 부탁 전이면 부탁, 아니면 `_offer_contest`(ConfirmScene)
- 진행: `FishingScene(contest=True)` → `_settle_contest`, 결과 카드 `_draw_contest`. ESC는 기권(참가비 환불 없음)
- 기록: `contest_best`, `contest_wins` 저장·NG+ 유지, 낚시 탭 하단 표시. 업적 `contest_champion`(연못의 챔피언)
- `catch_chance`를 `tools/balance_sim.py`에서 `gameplay/fishing.py`로 옮김(시뮬레이터는 import)
- 테스트: `test_fishing_contest`
- v0.32.0 실시간 순위판: `Contest(rng)`가 시작할 때 라이벌 5번 결과(`rival_casts`, 물고기 id 또는 None)를 미리 정하고,
  주인공이 한 번 던질 때마다 한 번씩 공개(`board()`, `last_catches()`). 그래서 최종 `standings()`는 대회 중 순위판과 항상 같음
  - 화면: 오른쪽 위 순위판(대회 n/5, 4명 순위·점수, "라이벌: …" 소식은 쉼표에서 줄바꿈). 결과 카드가 뜨면 순위판은 숨김

## 낚시꾼 브람의 연속 부탁 (v0.30.0)
- 설계: 설계안 A(연못가 낚시꾼 NPC 연속 부탁, 사용자 선택)
- NPC: `VillageScene.RESIDENTS["angler"]`, 위치 (8, 17) 연못 동쪽. 스프라이트 `angler`(`utils/pixel_art.py` `_npc_angler`: 밀짚모자, 흰 수염, 낚싯대)
- 부탁(`gameplay/quests.py`, 순서는 `ANGLER_CHAIN`): `_interact_angler`가 끝나지 않은 첫 부탁을 줌. 셋 다 끝나면 잡담
  - `sq_angler_crucian` 연못의 손님: 붕어 3마리 건네기 → 40G, 회복약 2
  - `sq_angler_carp` 금빛 전설: 금빛 잉어 1마리 건네기 → 120G, 고급 회복약 1
  - `sq_angler_master` 낚시 명인의 길: 물고기 6종 낚기 → 100G, 장신구 `master_float`
- 새 진행 방식(`sync_quest_progress`)
  - `"fish": id`: 지금 가방에 있는 수로 진행도를 셈(팔거나 요리하면 내려감). 완료 때 그만큼 가방에서 뺌. 완료 직전에 가방이 모자라면 거절
  - `"count": "fish_species"`: `fish_log` 종류 수
- 명인의 찌: 장신구 `fishing_zone: 1.4` → `FishingRound(zone_scale=...)`가 초록 칸을 넓힘(최대 0.5)
- 기록 페이지 부탁 목록을 3열 × 5줄(15개까지)로 바꾸고 글자를 11로 줄임
- 테스트: `test_angler_quests`. 부탁 개수 검사(11 → 14)와 보상 검사(물고기 건네기)를 기존 테스트에서 고침

## 시뮬레이터에 요리 반영 (v0.29.0 이후, 게임 코드 변경 없음)
- `tools/balance_sim.py --cook`: 지역을 끝낼 때마다 갈 수 있는 낚시터에서 6번 낚시(`CASTS_PER_REGION`, 성공률 `catch_chance` = 초록 칸 너비 기준 30~95%), 전투 드롭은 실제 규칙대로, 보스 직전에 해금됐고 만들 수 있는 요리 중 `dish_score`가 가장 높은 것을 먹음(보스 상태이상 `BOSS_STATUS`를 막으면 가산). 팔지는 않음
- 결과표에 `fed%`(요리를 먹고 싸운 비율)와 가장 많이 먹은 요리가 붙음. 한글이 깨지면 `PYTHONIOENCODING=utf-8`로 실행
- 측정(200회, 2026-12-03)
  - 지역당 5전투: 요리 없음 전 보스 100%, 사망 0.01 → 요리 있음 100%, 사망 0.00, 보스전 턴 1~2턴 단축
  - 지역당 4전투: 요리 없음 대지 80% · 얼음 94% · 화염 90% · 흑기사 90%, 사망 0.47 → 요리 있음 96% · 99% · 98% · 99%, 사망 0.10
  - 2회차(5전투): 둘 다 100%. 흑기사 턴 23.8 → 22.4
  - 가장 많이 먹은 요리는 붕어 조림(초반에 쉽게 열리고 싸서). 보스 직전 평균 공격력 +3~4, 방어력 +1~2
- 해석: 요리는 "4전투만 하고 넘어가는" 플레이어를 "5전투 수준"으로 끌어올림. 사용자 결정(2026-12-03): 요리를 챙기는 수고에 대한 보상으로 보고 수치는 그대로 둠
- 테스트: `test_balance_sim`(도구를 `importlib`로 불러와 낚시·요리 선택·플레이 흐름 검사)
- 재측정(200회, 2026-12-04, v0.38.2): 1회차 수치는 위와 같음. 2회차(지역당 4전투) 제단 보스는 4~10턴·100%로 쉽고, 최종 보스는 25턴·82%(요리 94%)로 길다. 텃밭 작물과 도감 장신구 `dex_charm`은 시뮬에 없음
- 2회차 보스 배율 분리(v0.38.3): `new_game_plus.BOSS_CYCLE_STEP`가 보스별로 `CYCLE_STEP`의 HP·피해 증가분을 대신함(바람 4.0/1.6, 대지 3.0/1.4, 얼음 4.6/1.5, 화염 2.4/1.2, 최종 0.4/1.2). `difficulty_of(field, enemy_id)`, `BattleEngine`이 적 id를 넘김
  - 측정(200회, 지역당 4전투): 2회차 제단 보스 10~14턴·92~98%, 최종 보스 15턴·89%(요리 96%). 전에는 제단 4~10턴·100%, 최종 25턴·82%
- 1회차 대지 보스 바위 골렘 HP 260 → 230(v0.38.4). 지역당 4전투 승률 80~86% → 92%, 14.5~15.3턴 → 13.5턴. 2회차 대지 배율은 2.6 → 3.0으로 올려 2회차 체감 유지(12.5턴·96%)

## 레시피 해금 (v0.29.0)
- 설계: 설계안 A(재료 발견 해금, 사용자 선택)
- 규칙(`gameplay/cooking.py`)
  - `STARTER_RECIPES`(붕어 조림, 슬라임 젤리 푸딩)는 처음부터 앎
  - `known_items(field)`: `fish_log`·`fish_bag`·`ingredient_log`·`ingredients`의 합. 필요한 것이 모두 여기 있으면 해금
  - `is_unlocked`(시작·`recipes_unlocked`·`recipes_cooked`·발견 조건 중 하나), `learn_recipes`(새로 열린 id를 `recipes_unlocked`에 넣고 돌려줌), `learned_text`, `hints`(낚시터 `FISHING_PLACES` / 떨어뜨리는 적 이름)
  - `can_cook`이 잠긴 요리를 거절함("아직 모르는 요리예요")
- 연결
  - 저장: `ingredient_log`(재료를 처음 얻은 기록), `recipes_unlocked`. 둘 다 2회차에 이어짐
  - `FieldScene.__init__`에서 `learn_recipes`를 조용히 한 번 호출 → 예전 세이브도 기록만큼 해금됨
  - `FieldScene.add_fish`가 새로 열린 레시피 id 목록을 돌려줌 → 낚시 결과 문구에 "새 레시피: ..." 추가
  - `resolve_battle_victory`에서 재료를 얻으면 `ingredient_log`에 기록하고 보상 문구에 새 레시피를 붙임
  - 부엌: 잠긴 줄은 `row_label` → "???", 오른쪽에 힌트. 위쪽에 "아는 레시피 n/17"
- 테스트: `test_recipe_unlock`

## 도감에 재료 표시 (v0.28.0)
- `StatusScene.bestiary_rows()`에 `drop`(재료 id 또는 None), `drop_known`(한 번 이상 처치)을 추가
- 도감 칸 셋째 줄 `_draw_drop`: 처치한 적은 재료 아이콘과 이름, 만나기만 한 적은 "재료 ???", 재료가 없는 적은 표시 없음
- 칸 높이를 92 → 100으로 늘림(4줄 × 104 간격이라 닫기 버튼 위에 들어감)

## 적 재료와 재료 요리 (v0.27.0)
- 설계: 설계안 B(새 효과 재료 요리) + 남는 재료는 로건에게 판매(사용자 선택)
- 재료(`gameplay/ingredients.py`): `INGREDIENTS` 8종(이름, 판매가, 아이콘 `shape`/`colors`), `DROPS`(적 id → (재료, 확률 0.35)), `roll_drop`, `sale_value`
  - 보스는 떨어뜨리지 않음. 해골 병사·심연 기사도 없음
  - `FieldScene.resolve_battle_victory(enemy_id, rng=None)`에서 굴림. 엔진은 자기 `rng`를 넘김. 보상 문구 끝에 재료 이름이 붙음
  - 저장: `ingredients`(종류당 최대 99). 2회차에는 이어지지 않음
- 재료 요리(`gameplay/cooking.py`): 레시피에 `ingredients`와 `effects`가 있음. 모든 레시피는 `fish`와 `bonus` 키를 가짐(빈 dict 가능)
  - `effects`: `start_heal`(전투 시작 HP), `victory_mp`(승리 MP), `immune`(poison/burn/stun), `gold`(골드 배율 추가분)
  - `needs(recipe)`로 생선·재료를 함께 다룸. `effect_text`, `meal_text`, `meal_effect(field, effect)`
  - 연결: `BattleEngine.__init__`(시작 회복, `engine.opening` → 전투 첫 문구), `_win`(MP), `FieldScene.immunities`, `resolve_battle_victory`(골드)
  - **식사 횟수 차감 위치를 `_tally`에서 전투 끝(`_win` 보상 처리 뒤, `_lose`, 도망)으로 옮김**. 마지막 전투에서도 MP·골드 효과가 적용되게 하려는 것
  - 면역 메시지는 장비/식사 공통으로 "독을(를) 막아냈다!" 형태로 바뀜
- 화면: 로사의 부엌에 탭(생선 요리/재료 요리, ←→). 가방에 "요리 재료" 칸(생선과 재료, Enter는 안내 문구만). 재료 아이콘은 `utils/fish_art.py` `draw_ingredient`
- 로건: 생선과 재료를 함께 팔지 물어봄
- 테스트: `test_ingredients`. 드롭이 무작위라 `test_more_quests`의 로건 테스트에서 재료를 비우게 함, `test_bag`의 칸 목록에 "요리 재료" 추가

## 요리 (v0.26.0)
- 설계: 식사 버프 방식(사용자 선택). 요리 장소는 여관 로사. 기본 재료는 아이템이 아니라 재료값(골드 `fee`)으로 냄
- 규칙(`gameplay/cooking.py`)
  - `RECIPES` 9종: 생선 `fish`({물고기 id: 수}), `fee`, 효과 지속 `battles`(3~6), `bonus`(attack/defense 고정치, evasion %p)
  - 물고기 9종이 모두 어떤 요리엔가 쓰임(테스트로 검사). 비싼 생선일수록 효과가 크고 길다
  - `can_cook`/`cook`(생선·골드 차감, `field.meal` 설정, `recipes_cooked` 기록), `meal_bonus(field, stat)`
  - 식사는 한 번에 하나. 새로 먹으면 바뀜
- 연결
  - `FieldScene.attack_power`/`defense_power`/`evasion`에 `meal_bonus`를 더함 → 전투·상태 화면에 자동 반영
  - `BattleEngine._tally`(승리·패배·도망 모두)에서 `field.finish_meal_battle()` 호출. 0이 되면 메시지와 함께 사라짐
    - 패배 후 "다시 도전"은 전투 전 스냅샷으로 돌아가므로 식사 횟수도 되돌아감
  - 저장: `meal`({id, battles} 또는 None), `recipes_cooked`. 2회차에는 `recipes_cooked`만 이어짐
  - 로사 대화의 `inn_offer` → `scenes/cooking_scene.py` `CookingScene`(장면 이름 `"inn_counter"`). 첫 줄이 "하룻밤 묵기"라 Enter 한 번이면 예전 숙박 확인창(`FieldScene.offer_inn_rest`)
  - 로건은 이제 물고기를 자동으로 사지 않고 `ConfirmScene`으로 물어봄(아니오여도 상점은 열림). `ConfirmScene`에 `on_no` 추가
  - 업적 `chef`(요리 9종 모두). 업적이 18개라 `StatusScene.achievement_cells()`가 줄 높이를 줄여 닫기 버튼 위에 맞춤(v0.25.0에서 17개일 때 마지막 줄이 닫기 버튼과 겹쳤던 문제도 해결)
  - 기록 페이지: 공격력·방어력 내역에 장신구 방어력과 식사 보너스 표시, 현재 식사와 남은 전투 수 표시
- 밸런스: 효과는 장신구 1개 수준(+3~+8)이고 전투 3~6번 한정. 시뮬레이터 `--cook`으로 측정함(아래 "시뮬레이터에 요리 반영" 참고)
- 테스트: `test_cooking`. `test_inn_apothecary`의 `talk_keeper`가 부엌 메뉴에서 Enter를 눌러 숙박으로 가도록 바뀜. `test_fishing`의 로건 판매 테스트를 확인창 방식으로 바꿈

## 낚시 (v0.25.0)
- 규칙·데이터(`gameplay/fishing.py`, 그림 없음)
  - `FISH` 9종: 사는 곳 `worlds`, 값 `price`, 초록 칸 너비 `zone`(0~1), 바늘 속도 `speed`, 입질 빈도 `weight`, 그림 색 `colors`
  - 낚시터는 `village`(연못), `field`(호수·강), `field_east`(숲 연못), `field_north`(얼음호수 `ice`). 용암은 안 됨
  - `spot_ahead(field)`: 바라보는 방향 0.75~1칸 앞이 물/얼음이면 그 타일
  - `FishingRound`: wait → bite(`BITE_WINDOW` 0.9초) → reel → caught/escaped. 기다리는 중에 누르면 달아남
- 화면(`scenes/fishing_scene.py` `FishingScene`, 장면 이름 `"fishing"`, 음악은 그대로 유지)
  - 결과는 `settle()`에서 한 번만 반영(`field.add_fish`, 저장). 끝난 뒤 스페이스로 다시 던지기, ESC로 필드 복귀
  - 물고기 그림은 `utils/fish_art.py` `draw_fish`(도형으로 그림, 실루엣 지원)
- 연결
  - `FieldScene.try_fishing()`을 필드·마을 `_interact`의 마지막(다른 대상이 없을 때)에서 호출
  - 저장: `fish_bag`(팔기 전, 종류당 최대 `CREEL_CAP` 99), `fish_log`(누적 기록). 2회차에는 `fish_log`만 이어짐
  - 로건에게 말을 걸면 `fish_bag`을 팔지 묻고(v0.26.0부터) → 상점 열림
  - 상태 화면 "낚시" 페이지(도감과 업적 사이). 탭 6개라 탭 버튼 폭을 줄임(`392 + index * 63`)
  - 업적 `angler`(10마리), `fish_master`(9종 모두). 조작법 화면에 낚시 줄 추가
- 테스트: `test_fishing`. 페이지 순서가 바뀌어 `test_bestiary`, `test_achievements`의 페이지 이동 횟수를 고침

## 그래픽 개편·시작 연출·세이브 삭제 (v0.24.0)
- 주인공 새 디자인(`utils/pixel_art.py`)
  - `_HERO_HEAD`/`_HERO_TORSO` 픽셀 문자 격자와 `_paint`로 그림. 구리빛 머리, 빨간 스카프(`HERO["scarf"]`)
  - 튜닉 색은 갑옷 6종마다 다름(`HERO_ARMOR`). 옆모습 스카프 끝은 걸음마다 날림(`_SCARF_TAIL`)
- 집 부품 조합(`utils/house_art.py`)
  - `HOUSE_STYLES` 6채: 벽 재질, 지붕 모양(gable/hip/gambrel/thatch), 창문, 문, 소품
  - 너비는 5칸 또는 7칸만 씀(홀수여야 문이 타일 가운데에 옴)
  - `general_store` 키는 실제로 가렌의 거처라 `knight_quarters`로 바꿈(방패 문장, 무기 걸이). 로건은 광장 노점 상인
- 비대칭 배치(맵 구조 4)
  - `village_scene.PLACES`(집 그림 기준 타일) → `house_plot(key)`이 벽 영역과 문 좌표를 계산함
  - `BUILDINGS`, `DISTRICT`, `HOUSE_EXITS`가 모두 여기서 나옴
  - 나무는 집 그림과 겹치면 자동으로 빠짐. 길은 `road_tiles()`에 절대 좌표로 적음
  - `save_migration.LAYOUT_VERSION = 4`: 예전 문 앞 좌표를 새 문 앞으로 옮김(`VILLAGE_DOORS_V4`)
  - 촌장 집, 분수, 시작 위치, 로건, 출입구 4곳은 그대로
- 새 게임 시작 연출(`gameplay/intro.py` `ChiefCallIntro`, `VillageScene.update`)
  - 단계: 페이드 인 → 토미가 뛰어옴 → 대화 → 촌장 집 문 앞까지 안내(문 위 "!") → 문 앞에서 대기
  - 새 게임만 `quest_flags["intro_seen"]=0`을 저장함. 이 값이 없는 예전 세이브에서는 연출이 나오지 않음
  - `FieldScene.input_locked`, `skip_cutscene()`, `dialogue_done(action)`은 다른 장면에서도 쓸 수 있는 일반 연결점
- 세이브 삭제: 타이틀 슬롯 화면의 휴지통 버튼 또는 Del 키 → 예/아니오 확인 → `SaveManager.delete(slot)`
- 새 테스트: `test_house_art`, `test_village_layout`, `test_intro`, `test_save_delete`. 걷기 테스트에도 추가함
- 배포 방식 변경: 태그 푸시 릴리즈 워크플로(`release.yml`)를 없애고, 로컬 EXE를 `gh`로 RPG와 배포용 공개 저장소 `csw94/Star`에 같이 올림

## 걷기·대기 애니메이션 (v0.9.0)
- 주인공(`utils/pixel_art.py`의 `_player`):
  - (v0.24.0에서 다시 그림: 머리·몸통은 `_HERO_HEAD`/`_HERO_TORSO` 격자, 팔은 `_hero_arms`, 다리는 `_hero_legs`. 아래 프레임 규칙은 그대로)
  - 정면·뒷모습·옆모습이 각각 따로 있고, 왼쪽은 오른쪽을 좌우 반전한 그림
  - 4프레임: 0 서기, 1 왼발, 2 서기, 3 오른발. 걸음을 디딜 때 상체가 1px 내려가고 팔이 흔들림
  - 장면에서는 `walk_frame(self.walk_clock)`을 씀. `walk_clock`은 초당 8씩 늘어남
- NPC: `npc_sprite(name, size, clock, seed)`
  - `idle_pose`가 숨쉬기(2.4초마다 머리가 1px 내려감)와 눈 깜빡임(3.7초마다)을 정함
  - NPC 눈 위치는 (6,8)과 (9,8)로 모두 같다고 가정함
- 적: `enemy_idle(name, box, clock)`이 `(그림, dy)`를 돌려줌
  - 스타일은 `IDLE_STYLES`: squash(슬라임류·버섯), hover(박쥐·하피). 나머지는 숨쉬기
  - 전투 화면과 던전 보스에 적용
- 테스트: `tests/test_walk_animation.py`

## 전투 시스템 개편 (v0.8.0)
- `gameplay/combat.py`의 `BattleEngine`: 한 턴 전체(주인공 행동 → 상태이상 → 적 행동)를 계산하고 이벤트 목록을 돌려줌. pygame 없이 테스트할 수 있음
  - 스킬 6종은 레벨에 따라 배움(`SKILLS`). 속성 약점은 1.5배, 저항은 0.5배. 독·화상·기절, 치명타 8%, 피해량 ±10%
  - 경험치와 레벨업: `FieldScene.gain_xp()`, `xp_to_next(level) = 20 + 15×level`. 레벨이 오를 때 `LEVEL_GAINS`만큼 능력치가 오름
  - 제단을 클리어해도 레벨은 더 이상 오르지 않음(능력치 보너스는 그대로)
- `scenes/battle_scene.py`: 이벤트를 하나씩 재생함. 돌진, 피격 흔들림·흰색 번쩍임, 떠오르는 숫자, 상태 배지, 스킬 목록(Esc로 뒤로), 승패 후 Enter로 계속
- 새 적 8종(`gameplay/enemies.py`, `_enemy()` 헬퍼):
  - 숲: 늑대, 독버섯
  - 협곡: 전갈, 도적
  - 화산: 불도마뱀, 마그마 슬라임
  - 던전: 박쥐, 해골 병사(그림 이름은 `skeleton_warrior`. 기존 `skeleton`은 장식용)
- 새 테스트: `tests/test_combat.py`, `tests/test_battle_scene.py`

## 세이브 위치 보정 (v0.9.2)
- 예전 세이브 위치 보정(`gameplay/save_migration.py`, `tests/test_save_migration.py`)
  - 맵 구조 버전
    - 1: v0.6.x 이하
    - 2: v0.7.0~v0.9.0. 필드 1.3배, 마을·제단 공터 +(3,2)
    - 3: v0.9.1~. 남쪽 필드 상하 반전
  - 이제 세이브에 `layout_version`을 저장함. 버전 기록이 없는 세이브는 DB의 `updated_at`(UTC)을 릴리즈 시각과 비교해 버전을 판별함
  - `SaveManager.load()`에서 변환함. 플레이어 위치, 필드별 열린 상자, 채집한 약초 좌표를 옮김. 던전·실내 좌표는 그대로
  - 맵 구조를 또 바꿀 때는 `LAYOUT_VERSION`을 올리고, `LAYOUT_SINCE`와 `_point_mover`에 단계를 추가할 것
- 아주 옛날 단일 `field` 세이브는 숲길 필드 입구에서 이어서 시작함(`main._create_world`)

## 전투 밸런스 (v0.10.0)
- 전투 밸런스 조정. 숫자는 `tools/balance_sim.py`로 시뮬레이션해서 정함
  - 목표: 필드 전투 3~4턴, 보스전 10~15턴. 지역당 4번 싸우면 보스 승률 약 85%, 5번 이상이면 거의 100%
  - 제단 보너스는 고유 효과만 남김: 바람은 회피 15%, 대지는 최대 HP +40·방어력 +4, 불은 공격력 +6. 공통으로 주던 +30 HP, +5 공격, +3 방어는 없앰(레벨업과 겹쳤기 때문)
  - 전투에서 이기면 MP +2 회복(`combat.VICTORY_MP`). 그전에는 MP를 회복할 방법이 레벨업뿐이었음
  - 던전마다 적 구성이 다름(`SHRINE_DUNGEONS[...]["monsters"]`)
  - 보스 HP: 하피 160, 골렘 260, 리자드맨 300, 말포스 580. 필드 적 HP는 약 20% 올림. 일반 적 경험치는 약 25% 올림
  - 시뮬레이터 실행: `.venv\Scripts\python.exe tools\balance_sim.py [지역당 전투 수] [반복 횟수] [--basic] [--plus] [--cook]`

## 휴식·상태 화면·소리 (v0.11.0)
- 침대 휴식: 마르타 오두막과 가렌 거처의 침대 옆에서 SPACE를 누르면 HP·MP가 모두 회복되고 저장됨(무료, `HouseInteriorScene._rest`)
- 상태 화면: I 또는 Tab 키로 열림(`scenes/status_scene.py`). 능력치와 그 출처, 장비, 소지품, 기술(미습득은 ??? 표시), 제단 인장, 부탁 진행도를 보여줌
- 소리(`utils/audio.py`)
  - 오디오 파일 없이 코드로 합성함. 사각파·삼각파·노이즈, `array('h')`, 22050Hz. numpy를 쓰지 않음
  - 효과음 21종(`SFX`)
    - 장면에서는 `BaseScene.sfx(name)`으로 재생함. `game.audio`가 없으면 조용히 넘어감
    - 전투 효과음은 `BattleScene._cue`가 이벤트 종류에 맞춰 고름
  - 배경음악 7곡(`MUSIC`: title, village, field, dungeon, battle, boss, final)
    - 직접 작곡한 짧은 반복곡이고, 시작할 때 백그라운드 스레드에서 미리 만들어 둠
    - 곡 선택은 `music_for(scene_name, enemy_id)`가 하고, 매 프레임 `Game.run`에서 갱신함. 상점·상태 화면에서는 원래 곡을 유지함
  - M 키로 음소거. 오디오 장치가 없으면 소리 없이 그대로 진행됨. 음량은 설정 화면에서 조절함

## 패배 후 선택·최종 보스 2페이즈 (v0.12.0)
- 패배 화면에서 "다시 도전"과 "마을로 돌아가기" 중 고름
  - `BattleScene.snapshot`은 전투 시작 직전의 `field.serialize()`임
  - 다시 도전하면 `Game.retry_battle(snapshot, enemy_id)`가 그 상태를 복원하고 같은 적과 다시 싸우게 함
- 최종 보스 2페이즈(`BattleEngine.phase`, `_check_phase`)
  - 흑기사 말포스의 HP가 절반 이하가 되면 한 번만 발동함. 상태이상 해제, 암흑 베기 +8, 어둠의 파동이 2턴마다 24 피해
  - 연출: 화면 번쩍임, 보랏빛 하늘, 보스 뒤의 기운, 효과음 `phase`, 전용 곡 `final`
  - `BattleScene.music_track`이 장면 기본 곡을 덮어씀(`Game.run`)
  - 시뮬레이터 결과: 지역당 4회 싸웠을 때 최종 보스 승률 약 81%, 5회 이상이면 100%

## 조작법·설정 화면 (v0.13.0)
- 타이틀 메뉴: 새 모험 시작 / 모험 이어하기 / 조작법 / 설정 / 게임 종료. `_choose_menu`는 순서가 아니라 메뉴 이름으로 동작을 고름
- 조작법 화면(`scenes/help_scene.py`): `CONTROLS`와 `TIPS` 목록을 그대로 그림. 키를 추가하면 이 목록과 README도 고칠 것
- 설정 화면(`scenes/settings_scene.py`): 타이틀 메뉴나 필드에서 O 키로 열림
  - 배경음악과 효과음 음량을 0~10 단계로 조절함(`Audio.set_volumes`)
  - 화면 크기는 1x, 1.5x, 2x, 전체 화면 중에서 고름
  - 설정은 `%APPDATA%/ChroniclesOfPixel/settings.json`에 저장됨(`utils/user_settings.py`)
- 화면 확대(`utils/display.py`)
  - 모든 장면은 800×600 `Game.canvas`에 그림. `Game.present()`가 이를 창 크기로 확대해서 그리고(nearest), 전체 화면에서는 4:3 비율로 가운데 맞춤
  - 마우스 좌표는 `display.map_events`가 캔버스 좌표로 바꿈. 장면 코드는 계속 800×600 좌표만 쓰면 됨
  - 모니터에 들어가지 않는 창 크기는 `available_modes`가 목록에서 뺌
- README를 현재 게임 내용에 맞게 다시 씀

## 장비 다양화 (v0.14.0)
- 데이터는 `gameplay/equipment.py`
  - 무기: `element`(일반 공격에 속성 적용), `crit`(치명타 확률 추가), `proc`(상태, 확률, 턴). 보스는 기절 확률이 절반
  - 방어구: `health`, `mp`, `immune`
  - 장신구 `ACCESSORIES`: `attack`, `evasion`, `victory_mp`, `immune`
  - 기존 ID(iron_sword, silver_sword, leather_armor, chainmail)는 예전 세이브를 위해 남겨 둠
- 장신구 칸이 새로 생김: 세이브에 `accessory`, `owned_accessories` 추가. 예전 세이브는 장신구 없음(None)으로 시작함
- `FieldScene`
  - 장비 정보: `weapon_info`, `armor_info`, `accessory_info`
  - 능력치: `attack_power`(장신구 공격력 포함), `evasion`(바람의 가호 + 장신구), `immunities`
  - `equip(kind, id)`는 방어구의 최대 HP·MP 차이를 함께 반영함
- 상점(`scenes/shop_scene.py`)
  - 무기·방어구·장신구·소모품 탭으로 나뉨
  - 파는 물건은 `shop_stock(정화한 제단 수, 종류)`로 정함. `tier`는 그 물건이 나오는 데 필요한 제단 수
  - 이미 가진 장비는 무료로 다시 장착할 수 있음
- 별빛의 검은 빛 속성. 주인공 그림의 칼날 색이 무기에 따라 바뀜(`HERO_BLADES`)
- 시뮬레이터는 강철 장검과 흉갑만 사도록 되어 있음. 새 장비를 쓰면 시뮬레이션 결과보다 조금 쉬워짐

## 북쪽 제단 그리는 순서 수정 (v0.14.1)
- 북쪽 제단 공터의 그리는 순서를 고침(`ShrineClearingScene`)
  - 고치기 전에는 제단 받침·기둥·분수·아치를 주인공 위에 무조건 덮어 그려서, 제단 앞에 선 주인공이 가려졌음
  - 지금은 받침(바닥)을 먼저 깔고, 기둥 4개·분수·남쪽 아치·주인공을 발 위치 기준으로 뒤에서 앞 순서로 그림(`_depth_items`, `depth_order`)
  - 주인공은 제단 주변(`HERO_ZONE`), 남쪽 문 근처, 맨 위 울타리 바로 아래에 있을 때만 다시 그림
  - 테스트: `tests/test_shrine_clearing_depth.py`

## CI·별빛 심연·지도·서브퀘스트 (v0.15.0)
- CI와 릴리즈 노트(`.github/workflows/ci.yml`, `tools/release_notes.py`). 예전 `release.yml`(태그 푸시 시 Actions 빌드)은 v0.24.0 이후 삭제함
  - `main`에 푸시할 때마다 테스트가 돌아감
- 릴리즈는 로컬에서 빌드한 EXE를 `gh release create`로 RPG와 Star 두 곳에 올림. 릴리즈 노트는 이 파일의 "릴리즈 기록" 줄(`- **vX.Y.Z:** ...`)에서 가져오므로, **릴리즈 전에 릴리즈 기록을 먼저 적을 것**
  - Python은 로컬과 같은 3.14. `test_release_tooling`이 버전이 같은지 검사함
- 엔딩 후 던전 별빛 심연(`POSTGAME_DUNGEONS["shrine_abyss"]`, 3층)
  - `DUNGEONS = SHRINE_DUNGEONS + POSTGAME_DUNGEONS`. 층 수는 `floors`, 층별 상자는 `floor_chests`로 정함. 층이 3개 이상인 던전에서는 EXIT가 위층, STAIRS가 아래층으로 이어짐
  - 입구는 북쪽 제단. 최종 보스를 쓰러뜨린 뒤 제단을 조사하면 `enter_abyss`가 실행됨. 제단 공터로 나올 때는 `return_pos`에 놓임
  - 적 3종과 보스 `abyss_lord`는 기존 그림을 `_abyssal()`로 보랏빛으로 바꾼 것. 보스 패턴 `abyss`는 3턴마다 52 고정 피해
  - 보상: 2층 상자 `accessory:star_amulet`, 보스 처치 시 `abyss_crown` + 500G. 플래그는 `quest_flags["abyss_lord"]`
  - 시뮬레이션(본편을 지역당 5회씩 싸우고 클리어, 용비늘 갑옷·힘의 팔찌 장착 가정): 층마다 2번 싸우면 보스 승률 약 45%, 4번이면 약 90%
- 지도 페이지와 다음 목표
  - 상태 화면에서 ←→로 기록과 지도를 오감(`StatusScene.page`)
  - 장면마다 `map_markers()`로 표시할 지점을 넘겨줌. 다음 목표는 `gameplay/objectives.py`의 `next_objective`
- 서브퀘스트 3개 추가: 숲의 사냥꾼(광장 주민, 숲늑대 4), 용암석 수집(로건, 제단을 하나 정화한 뒤, 마그마 슬라임 3), 동굴 소탕(가렌, 옛 검 부탁을 마친 뒤, 동굴 박쥐 4)
  - 처치 수를 세는 부탁은 `KILL_QUESTS` 표에, 보상은 `QUEST_REWARDS` 표에 있음
  - 보상 장신구: 늑대 송곳니 부적(치명타 +10%), 용암석 팔찌(공격 +3, 화상 면역), 수호자의 훈장(방어 +5). 이제 장신구가 치명타와 방어력도 올릴 수 있음

## 서리 고원과 네 번째 제단 (v0.16.0)
- 제단이 4개가 됨: `gameplay/world_data.SHRINES`에 얼음 제단을 추가함. 북쪽 길은 `NORTH_UNLOCK`(2곳)을 정화하면 열림
  - 별빛의 검은 인장 4개가 있어야 깨어남. 단, 이미 3개로 깨운 예전 세이브는 그대로 유지함(`check_fountain_awakening`)
  - 얼음의 가호: 최대 MP +12, 방어력 +2. 촌장·분수·에필로그·목표 안내·상태 화면·상점 단계가 모두 4개 기준
- 서리 고원(`FIELD_ROUTES["field_north"]`, 테마 `snow`)
  - 북쪽 제단 공터의 `NORTH_GATE`(15,1)로 들어감. 잠겨 있을 때는 아치에 얼음판이 그려짐
  - 돌아올 때는 route의 `home` 값(`village_north_shrine`)으로 감
  - 지형: 얼어붙은 호수 `FieldScene.ice`(`ice_edge_*`), 눈 바닥 `snow_*`, `tree_snowpine`, `icerock_*`
  - 적: 서리 늑대(그림 이름 `frost_wolf`. `snow_` 접두사는 바닥 타일이 쓰므로 피함), 얼음 슬라임, 서리 정령(새로 그림). 얼음 슬라임·늑대는 `_frosted()`로 기존 그림을 바꾼 것
- 빙결(`freeze` 패턴): 25% 확률로 주인공에게 기절(1턴)을 걸어 다음 행동을 건너뛰게 함. 바로 다시 얼지는 않음(`BattleEngine.thawed`). 라운드 후반 처리는 `_round_tail`로 분리함
- 얼음 제단(`SHRINE_DUNGEONS["shrine_ice"]`, 2층): 보스 빙결 리자드킹(`blizzard` 패턴: 3턴마다 눈보라 30 피해, 35% 확률로 빙결)
- 밸런스: 시뮬레이터 지역 순서를 동 → 서 → 북 → 남으로 바꿈. 지역이 늘어난 만큼 불꽃 신전(HP 360)과 말포스(HP 720, 공격 58)를 강화함. 지역당 4번 싸우면 보스 승률 약 95%

## 서리 고원 마무리·고레벨 스킬 (v0.17.0)
- 필드 NPC를 일반화함: route의 `npc` 값(`{"pos", "sprite", "quest"}`)으로 정함. 토비는 예전의 `toby` 키로 그대로 동작함. 코드 안에서는 `FieldScene.field_npc`와 `toby_position`(NPC 위치)을 씀
- 서리 고원 사냥꾼 하른(새 그림 `hunter`, (24,20)): 부탁 `sq_frost_hunt`(서리 정령 4마리). 보상은 `frost_heart`(빙결 면역, 공격 +2)와 120G
- 상점이 제단을 정화할 때마다 늘어남
  - 제단 2곳: 따뜻한 목도리(빙결 면역, 회피 +3%)
  - 제단 3곳: 폭풍 할버드(바람 속성, 공격 18, 치명타 +6%)
  - 제단 4곳: 오로라 갑옷(방어 14, HP +40, MP +8)
  - 빙결 면역은 `immune: "stun"`으로 표현함
- 고레벨 스킬: 별빛 폭풍(Lv.10, MP 10, 빛 속성, 위력 30), 성스러운 기도(Lv.12, MP 12, 회복 160 + 레벨×4, 상태이상 해제). 전투 화면 스킬 버튼은 4열, 상태 화면 기술 목록은 3열
- 별빛 심연 재조정: 지역이 늘고 스킬이 생겨 쉬워졌기 때문에 강화함(녹스 HP 1100, 공격 86. 심연 적 HP·공격 약 10~15% 상승). 층마다 2번 싸우면 보스 승률 약 60%, 4번이면 약 80%, 6번이면 약 90%

## 플레이 기록·퀘스트 데이터 정리 (v0.18.0)
- 플레이 기록: 세이브에 `play_time`(초)과 `stats`(wins, losses, flees)를 저장함
  - 시간은 `Game.count_play_time`이 셈. 타이틀 화면에서는 세지 않음
  - 전투 결과는 `BattleEngine._tally`가 셈
  - 세이브 슬롯 카드에는 `gameplay/records.slot_summary`로 레벨·플레이 시간·인장 수·엔딩 여부를 표시함. 엔딩 카드에는 `EpilogueScene.record_rows`로 플레이 시간과 전투 승리 수를 표시함
- 퀘스트 데이터: 부탁 7개의 이름, 목표 수, 처치 대상(`kill`), 필요 아이템(`requires_item`), 대사(`offer`/`done`), 보상(`reward`)이 `gameplay/quests.py`의 `QUESTS` 한 곳에 있음
  - **부탁을 추가하는 법**
    1. `QUESTS`에 항목을 추가함
    2. 의뢰인 NPC를 만지는 장면에서 `self._offer_sidequest("sq_...")`를 호출함
    3. 처치형 부탁이면 `kill`만 적으면 진행도가 자동으로 오름
  - 세이브의 `sub_quests`, 상태 화면 이름, 보상 지급은 모두 이 표를 따름. `test_quest_data`가 표의 일관성과 보상 지급을 검사함

## 난이도·도감·자동 저장 (v0.19.0)
- 난이도(`gameplay/difficulty.py`): `DIFFICULTIES`의 easy/normal/hard 배율(`enemy_hp`, `damage`, `gold`)
  - 적 HP는 `BattleEngine.__init__`에서, 받는 피해는 `_hit_hero`에서, 골드는 `resolve_battle_victory`에서 배율을 곱함
  - 세이브에 `difficulty`를 저장함. 예전 세이브와 잘못된 값은 normal로 처리함
  - 타이틀에서 슬롯을 고른 뒤 `mode == "difficulty"`로 난이도를 고름. 모험 중에 설정 화면을 열면 난이도 줄이 추가됨(`SettingsScene.rows`)
  - 밸런스 시뮬레이터는 normal 기준
- 도감: 세이브에 `bestiary`({적 id: 처치 수}, 0이면 만나기만 함)를 저장함. 전투를 시작할 때 등록되고, 이기면 수가 오름
  - 상태 화면 세 번째 페이지(`PAGES`)에 6열 그리드로 표시함
  - 장비 수집 수는 `LEGACY_IDS`를 뺀 전체 장비 기준
- 자동 저장: `main.AUTOSAVE_SECONDS`(60초)마다 `Game.tick_autosave`가 저장함
  - 장면이 필드 계열일 때만 저장하고, 대화 중이면 대화가 끝난 뒤로 미룸
  - 저장하면 HUD에 "자동 저장됨"이 표시됨(`autosave_flash`)
  - 창을 닫을 때는 `Game.shutdown`이 모험 중이면 저장함

## 업적·회차 플레이·조작 편의 (v0.20.0)
- 업적(`gameplay/achievements.py`): `ACHIEVEMENTS`에 14개가 있고, 각각 `check(field)` 함수로 달성 여부를 판정함
  - 판정은 `Game.save_game`이 저장할 때마다 `check_achievements`를 호출해서 함. 새로 달성하면 효과음이 나고, `field.achievement_toasts`에 쌓인 알림을 HUD가 3초씩 차례로 띄움
  - 세이브에 `achievements` 목록을 저장함. 상태 화면 네 번째 페이지에 표시됨
- 회차 플레이(`gameplay/new_game_plus.py`)
  - 엔딩 후 촌장 대화의 `offer_new_game_plus`가 `ConfirmScene`(예/아니오, 기본값은 아니오)을 띄움. 예를 고르면 `Game.start_new_game_plus`가 같은 슬롯에서 다음 회차를 시작함
  - 이어지는 항목은 `CARRIED` 목록. 나머지(이야기 플래그, 부탁, 상자, 약초, 중요 물품, 위치)는 초기화됨. `prologue_done`은 1로 시작함
  - `cycle`이 오를 때마다 `cycle_multipliers`가 적용됨: 적 HP +160%, 받는 피해 +60%, 골드·경험치 +30%(v0.23.0에서 조정). `difficulty_of`가 난이도 배율과 곱해서 돌려줌(`xp` 키 추가)
  - 시뮬레이터 `--plus` 결과: 2회차 제단 보스는 넘겨받은 주인공이 쉽게 이기고, 최종 보스 승률은 약 75%
- 조작 편의
  - 대화 타자 효과: `TEXT_SPEEDS`(초당 18/40/90 글자 또는 즉시)
    - 설정의 `text_speed`(settings.json)로 속도를 정함
    - 행동 키를 누르면 `_press_dialogue`가 먼저 줄을 완성하고, 다시 누르면 다음 줄로 넘어감
  - 필드와 실내에서 Enter와 Z도 스페이스와 같은 행동 키(`ACTION_KEYS`)
  - 완전한 키 재설정은 하지 않음. 모든 장면이 키를 직접 확인하고 있어서 입력 처리를 한곳으로 모으는 작업이 먼저 필요함

## 마을 확장 (v0.21.0)
- 마을을 44×30으로 확장함(`VillageScene.COLS, ROWS`)
  - 기존 32×21 마을은 좌표를 그대로 두었으므로 세이브 보정이 필요 없음
  - 동쪽·남쪽 출입구만 새 가장자리로 옮김((43,10), (15,29)). 필드에서 돌아오는 위치(`return_village`)도 함께 옮김
  - 새 건물은 `DISTRICT`에, 주민은 `RESIDENTS`에 정의함. 기존 `BUILDINGS`(원래 세 건물, 골목 테스트용)와는 따로 관리함 (v0.23.0부터 주인은 실내에 있고, v0.24.0부터 크기·위치는 `PLACES`/`house_plot`에서 나옴)
  - 새 NPC 그림: innkeeper, blacksmith, librarian, apothecary, child
- 여관(로사): `inn_offer` → `ConfirmScene` → `rest_at_inn`. 숙박비는 10 + 2×레벨. 소문은 `RUMOURS` 목록에서 플레이 시간 1분마다 바뀜
- 물약 상점(미라): `ShopScene(game, "mira")`
  - `SHOP_ITEMS`의 `shop` 키로 상점을 구분함(기본값 logan)
  - 새 소모품은 `CONSUMABLES`에 있음: 마나 물약, 해독제, 엘릭서(3개까지). 세이브에는 `items` 가방으로 저장하고, 회복약 두 종류는 기존 필드를 그대로 씀
  - 전투의 "아이템" 버튼이 `item_list`를 열고, `act("item", id)`를 호출함. id 없이 `act("item")`을 부르면 예전처럼 자동으로 포션을 씀(시뮬레이터가 이 방식을 씀)
- 대장간(브론): `SmithyScene`
  - 장착 장비를 +3까지 강화함(무기 +3 공격, 방어구 +2 방어). 비용은 `upgrade_cost`. 세이브의 `upgrades`({장비 id: 단계})에 저장함
- 도서관(에델): `LibraryScene`. 책 데이터는 `gameplay/library.py`의 `BOOKS`(6권). 읽은 책은 세이브의 `books_read`에 저장하고, 모두 읽으면 "도서관의 학자" 업적을 얻음(업적 15개)
- 새 부탁 4개(전체 11개)
  - sq_inn_stew: 북쪽 길이 열린 뒤에 부탁함
  - sq_smith_ore
  - sq_library: `count: "bestiary"`. `sync_quest_progress`가 도감 수로 진행도를 맞춤
  - sq_tomi
  - 의뢰인은 `quest_due`일 때 부탁을 먼저 꺼내고, 그 밖에는 원래 기능(상점·대장간·도서관)을 엶
- 시뮬레이터는 대장간 강화와 새 소모품을 쓰지 않음. 실제 플레이는 시뮬레이션 결과보다 조금 쉬워질 수 있음

## 가방 (v0.22.0)
- 상태 화면의 다섯 번째 페이지 `bag`. 필드와 실내에서는 B 키로 바로 열림(`Game.open_status("bag")`)
- `StatusScene.bag_rows()`가 소모품·무기·방어구·장신구·중요 물품을 섹션 머리말과 함께 나열함. 빈 섹션에는 "(없음)" 줄이 들어감
  - 커서는 머리말과 빈 줄을 건너뜀. 한 화면에 `BAG_ROWS_VISIBLE`(16)줄씩 스크롤함
- Enter 동작
  - 소모품: `FieldScene.use_item_outside`. HP·MP가 가득 차 있거나 해독제처럼 회복 효과가 없으면 쓰지 않음
  - 무기·방어구: `equip`
  - 장신구: 장착 중이면 `unequip_accessory`, 아니면 장착함

## 건물 실내와 회차 재조정 (v0.23.0)
- 여관, 대장간, 도서관, 물약 상점에 실내(`village_inn`, `village_smithy`, `village_library`, `village_apothecary`)를 만듦
  - `HouseInteriorScene`의 `LAYOUTS`, `HOUSES`, `KEEPERS`, `FLAVOUR`에 등록함
  - 마을의 `DISTRICT` 항목은 `npc`·`sprite` 대신 `door`·`world`를 가짐. 문(지도 마커 `door`)에서 SPACE를 누르면 들어감. `HOUSE_EXITS`로 같은 문 앞에 나옴
  - 주인 대화는 `FieldScene.visit_keeper(name)`으로 옮김(`RUMOURS`, `inn_price`, `inn_rumour`, `rest_at_inn` 포함). 마을과 실내가 함께 씀
  - 여관 실내의 침대는 장식임. 휴식은 로사에게 돈을 내고 함
  - 지도 그래프(`world_data`)와 마을 음악(`village_` 접두어)에도 반영함
- 밸런스 시뮬레이터 `tools/balance_sim.py`
  - 기본으로 대장간 강화와 마나 물약까지 사용함. `--basic`은 이전 방식, `--plus`는 2회차까지 측정함 (보스는 v0.38.3에서 `BOSS_CYCLE_STEP`으로 따로 조정)
  - 1회차 결과는 변하지 않음(남는 골드가 거의 없어 강화를 못 함)
  - 2회차는 너무 쉬웠음. 그래서 `CYCLE_STEP`을 적 HP +160%, 받는 피해 +60%로 올림. 이제 2회차 최종 보스 승률은 약 75%
    - 이 수치는 지역당 4전투 기준(`balance_sim.py 4 --plus`). 기본값 5전투로 재면 100%. 2026-12-03 재측정: 4전투 82%, 3전투 28%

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
- **v0.9.0:** 주인공 방향별 4프레임 걷기, NPC 숨쉬기·눈 깜빡임, 적 대기 동작(위 절 참고)
- **v0.8.0:** 전투 개편. 스킬, 속성, 상태이상, 경험치와 레벨업, 지역별 적 8종, 전투 연출(위 절 참고)
- **v0.7.2:** 타이틀 화면을 "밤의 오크밸리" 장면으로 바꿈(`utils/title_art.py`). 별·반딧불이 애니메이션, 나무 판자 하단 띠 포함
- **v0.7.1:** 마을 건물 사이에 걸어갈 수 있는 통로를 확보함(오두막↔촌장 집 3칸, 촌장 집↔잡화점 2칸)
- **v0.7.0:** 그래픽 전면 개편, UI, 맵 30% 확장, 던전·전투 톤 통일(아래 "완료된 작업" 참고)

## 완료된 작업 (v0.6.3 → v0.7.0)
1. **마을 외부**
   - 체커보드 없는 풀 타일, 테두리 있는 흙길
   - 나무 3종(둥근 나무, 과일나무, 침엽수), 꽃·조약돌 장식, 나무 울타리, 그림자
   - 지붕 색 통일(`ROOFS`): 오두막 청록, 상점 테라코타, 촌장 집 벽돌색 (v0.24.0부터 `ROOFS`는 촌장 집만 쓰고, 나머지 집은 `utils/house_art.py`)
   - 출입구는 나무 아치(`gate_arch`)
2. **집 내부**
   - 아담한 방으로 줄이고, 집마다 테마를 줌: 약초상 오두막, 노기사 거처, 촌장 집무실
   - 가구 목록(`LAYOUTS`) 하나에서 그림과 충돌을 함께 만듦
3. **필드**
   - 테마별 바닥: 숲은 풀(`grass_`), 협곡은 붉은 흙(`canyon_`), 화산은 화산재(`ash_`)
   - 바위 3종: 붉은 사암(`rock_`), 현무암(`basalt_`), 이끼 바위(`mossrock_`)
   - 굳은 표면이 있는 용암(`lava_edge_`), 거품 테두리가 있는 물가
4. **캐릭터**
   - NPC를 주인공과 같은 16×24 비율로 다시 그림(`NPC_SIZE=(32,48)`)
   - 공통 외곽선(`_outline`) 적용
   - 광장 주민 전용 그림(`townsfolk`)
5. **UI**(`utils/ui.py`)
   - 하단 상태창과 대화창은 나무 프레임 + 양피지
   - 타이틀·상점·전투 메뉴와 버튼은 호두나무색 프레임
6. **맵 면적 약 30% 확장**
   - 마을과 북쪽 제단 공터: 25×16 → 32×21
   - 필드 3곳: 40×24 → 52×31
7. **던전과 전투**
   - 던전: 제단마다 바닥·벽 팔레트가 다르고, 벽 앞면·윗면 구분, 횃불, 계단, 장식
   - 적 전용 그림: 고블린, 하피, 골렘, 리자드맨. 슬라임을 다시 그리고 흑기사에 외곽선 추가
   - 전투 배경 7종, 싸우는 장소에 따라 자동 선택
   - 던전에서 대화창이 가려지던 버그 수정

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

## 남은 작업 및 아이디어
- 필수로 남은 작업은 없음
- 사용자 결정 대기
  - `csw94/RPG` 비공개 전환은 보류 중. 사용자가 정확히 지시하기 전에는 공개 범위를 바꾸지 말 것(한 번 미리 바꿨다가 되돌린 적 있음)
  - 비공개로 바꾸면 RPG 릴리즈도 함께 숨겨짐. 그때는 CLAUDE.md 5번(두 곳 업로드)을 Star만 올리도록 고칠지 함께 확인할 것
- 선택 과제
  - 이번 그래픽 개편을 직접 플레이로 확인: 주인공 색감, 집 크기와 위치, 토미 연출 속도(`gameplay/intro.py`의 `RUN_SPEED`, `LEAD_SPEED`)
  - 다른 NPC나 필드에도 `PLACES`/`house_art` 방식이나 `input_locked` 연출 연결점을 재사용할 수 있음
  - 낚시 후속: 직접 플레이로 난이도(`FISH`의 `zone`/`speed`, `BITE_WINDOW`) 확인
  - 요리 후속: 효과 수치와 드롭 확률(`DROP_CHANCE`) 체감 확인. 요리 효과 수치는 그대로 두기로 함(2026-12-03 사용자 결정)
  - 직접 플레이한 뒤의 피드백 반영: 소리 음량·곡 분위기(`SFX_VOLUME`, `MUSIC_VOLUME`, `MUSIC`), 난이도(`tools/balance_sim.py`로 다시 측정)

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
| `gameplay/library.py` / `gameplay/new_game_plus.py` / `gameplay/achievements.py` | 도서관 책 / 회차 플레이 / 업적 |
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
