# ============================================================
# 게임 데이터 — 아이템/적/이벤트/설정은 여기만 고치면 됩니다.
# 데미지 타입: r=Red(체력) w=White(정신력) b=Black(체력+정신력 각각) p=Pale(최대체력 %)
# 스탯 키:     h=체력  s=정신력  a=속도
# ============================================================
CONFIG = dict(
    title="텍스트 로그라이크",
    hp=20, sp=20, speed=20,          # 기본 능력치
    unarmed=("r", 1),                # 무기 없을 때 공격 (임시값)
    gauge=100,                       # 행동 게이지 최대치 (속도 스탯만큼 초당 충전)
    regen=1,                         # 플레이어 턴(행동)마다 체력 재생 (실낙원 무기 착용 중에는 막힘)
    special_cd=3,                    # 특수 공격(피해 2배) 쿨타임 턴 수
    enemy_count=(1, 3),              # 일반 전투에서 한 번에 나오는 적의 수 (최소, 최대) — 임시값. 보스는 항상 1명
    bag=10,                          # 가방 기본 칸 수 (보스 처치마다 +1)
    boss_stat=1,                     # 보스 처치 시 선택한 스탯 증가량
    boss_heal=0.3,                   # 보스 처치 후 체력·정신력 회복 비율
    panic_turns=5,                   # 체력형 패닉: 기본 공격만 가능한 턴 수
    panic_recover=0.5,               # 패닉이 끝난 뒤 회복되는 정신력 비율 (임시 가정)
    rooms_per_boss=5,
    room_weights=dict(battle=50, chest=25, event=25),
    floor_scale=0.3,                 # 층마다 적 체력/공격 증가율
    grade_in_chest=True,             # 상자 아이템도 등급 확률표를 따름 (False면 기본 아이템 중 균등)
)

GRADES = ["ZAYIN", "TETH", "HE", "WAW", "ALEPH"]
# 등급별 등장 확률(%). 1층과 12층만 적으면 사이 층은 직선으로 보간, 12층 이후는 12층과 동일.
# 해당 등급에 '기본' 아이템이 없으면 그 등급은 빼고 나머지 비율로 다시 계산.
GRADE_ODDS = {1: [75, 13, 7, 4, 1], 12: [10, 15, 25, 35, 15]}

# 아이템은 items_data.py(자동 생성)에 있음. source: "기본"=상자/이벤트 랜덤, "이벤트"=특정 이벤트의 ("give", id), "보스"=보스 처치 보상
# slot: gift(가방에 있으면 스탯 적용) / weapon, suit(착용). 가방 크기: gift 1칸, weapon·suit 2칸(착용하면 0칸), size=n 으로 변경 가능
from items_data import ITEMS  # items.csv → `python import_items.py items.csv` 로 생성

# 특수능력 중 표에 수치가 없는 것의 임시값 (직접 조정하세요)
FX = dict(
    harmony_turns=5,      # 하모니 gift: W 피해에 맞으면 속도 +10 이 유지되는 턴 수 (임시값)
    red_eye_speed=5,      # 적안 무기/방어구: 최대 체력 40 이상일 때 각각 속도 +n
    laugh_slow=2,         # 웃음 무기: 공격 시 적 속도 -n
    laugh_suit_heal=3,    # 웃음 방어구: 적 처치·방 이동 시 체력 +n
    eden_slow=2,          # 실낙원 무기: 공격 시 적 속도 -n
    eden_heal=2,          # 실낙원 무기: 공격 시 체력·정신력 +n
)

# 공격 한 번에 모든 적을 때리는 무기 (표의 "모든 적을 공격" / 실낙원 무기). 빼려면 목록에서 지우세요.
AOE_WEAPONS = ("실낙원_weapon", "마탄_weapon")

# ---- 아래 적/이벤트는 임시 데이터입니다. 정해둔 것으로 교체하세요 ----
# atk=(타입, 수치) / speed 는 플레이어 속도(기본 20)와 같은 척도 / 적은 정신력 피해를 받아도 체력만 깎임
ENEMIES = [
    dict(name="임시 적 (R형)", hp=12, speed=16, atk=("r", 3), min_floor=1),
    dict(name="임시 적 (W형)", hp=12, speed=26, atk=("w", 4), min_floor=1),
    dict(name="임시 적 (B형)", hp=14, speed=20, atk=("b", 2), min_floor=2),
    dict(name="임시 적 (P형)", hp=16, speed=22, atk=("p", 10), min_floor=2),
]
# 보스 name 이 items.csv 의 '환상체' 열과 같으면, 그 보스를 잡았을 때 해당 환상체의 '보스 처치' 장비가 나옵니다. (스탯은 임시값)
BOSSES = [
    dict(name="백야",   hp=45, speed=22, atk=("w", 5), min_floor=1),
    dict(name="종말새", hp=50, speed=24, atk=("b", 4), min_floor=1),
]

# 효과: ("say", 글) ("take", 타입, 수치) ("heal_hp", n) ("heal_sp", n) ("give", 아이템id) ("give_random",)
EVENTS = [
    dict(id="altar", once=True, text="제단 위에서 은은한 빛이 흐른다.", choices=[
        dict(label="손을 뻗는다", fx=[("give", "축복_gift")]),
        dict(label="지나친다", fx=[("say", "빛은 조용히 사그라든다.")]),
    ]),
    dict(id="box", text="낡은 보관함이 놓여 있다.", choices=[
        dict(label="연다", fx=[("give_random",)]),
        dict(label="지나친다", fx=[("say", "발걸음을 옮긴다.")]),
    ]),
    dict(id="whisper", text="어디선가 속삭이는 소리가 들린다.", choices=[
        dict(label="귀를 기울인다", fx=[("take", "w", 4), ("give_random",)]),
        dict(label="무시한다", fx=[("say", "소리는 곧 멀어졌다.")]),
    ]),
]
