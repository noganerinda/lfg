"""게임 로직 (pygame 없음). UI는 game.actions 의 (라벨, 함수) 를 버튼으로 그리면 됩니다."""
import random
import data as D

LABEL = {"h": "체력", "s": "정신력", "a": "속도"}
KEY = {"h": "hp", "s": "sp", "a": "speed"}
SLOT = {"gift": "ego gift", "weapon": "ego weapon", "suit": "ego suit"}


def rnd(v):  # 사사오입 (음수는 회복)
    return int(v + 0.5) if v >= 0 else -int(-v + 0.5)


def title(i):
    it = D.ITEMS[i]
    return it["name"] + (" (%s)" % it["kind"] if it.get("kind") else "")


def size(i):
    it = D.ITEMS[i]
    return it.get("size", 1 if it["slot"] == "gift" else 2)


def dmg_parse(d):
    """무기 피해 (타입들, 최소, 최대, 모드). 모드: ""(고정 타입) / "alt"(번갈아) / "random"(무작위)"""
    nums = [x for x in d[1:] if isinstance(x, int)]
    mode = next((x for x in d[1:] if isinstance(x, str)), "random" if len(d[0]) > 1 else "")
    return d[0], nums[0], nums[-1], mode


def special(i): return " / ".join(D.ITEMS[i].get("fx", []))


def describe(i):
    it, p = D.ITEMS[i], []
    if "dmg" in it:
        t, lo, hi, mode = dmg_parse(it["dmg"])
        p.append("%s %s" % ("/".join(t.upper()) if mode == "alt" else "전속성" if mode == "all" else "랜덤" if len(t) > 1 else t.upper(), lo if lo == hi else "%d~%d" % (lo, hi)))
    p += ["%s%+d" % (LABEL[k], v) for k, v in it.get("stats", {}).items()]
    p += ["%s×%s" % (t.upper(), m) for t, m in it.get("res", {}).items()]
    return " ".join(p)


def grade_odds(floor):
    """층에 따른 등급별 확률(%). 최소/최대 층 사이는 직선 보간, 그 밖은 끝값 고정."""
    ks = sorted(D.GRADE_ODDS)
    (f0, a), (f1, b) = (ks[0], D.GRADE_ODDS[ks[0]]), (ks[-1], D.GRADE_ODDS[ks[-1]])
    t = (min(max(floor, f0), f1) - f0) / (f1 - f0)
    return [x + (y - x) * t for x, y in zip(a, b)]


class Game:
    def __init__(s):
        s.floor, s.room, s.kills, s.bosses = 1, 0, 0, 0
        s.eq, s.bag, s.bonus = {"weapon": None, "suit": None}, [], {"h": 0, "s": 0, "a": 0}
        s.done, s.foes, s.log, s.actions = set(), [], [], []
        s.boss_killed, s.drops = None, []
        s.restart = s.bag_req = s.warp = s.p_ready = False
        s.pending, s.panic_turns, s.pg, s.hits = None, 0, 0.0, 0
        s.laugh, s.buff = 0, {"atk": 0, "slow": 0, "harmony": 0}
        s.cd, s.shield, s.last_boss = 0, 0, ""
        s.hp, s.sp = s.max_hp, s.max_sp
        s.say("모험이 시작된다.")
        s.next_rooms()

    # ---- 능력치 (가방 속 gift + 착용 장비 + 보스 보너스 적용) ----
    def stat(s, k):
        act = [i for i in s.bag if D.ITEMS[i]["slot"] == "gift"] + [i for i in s.eq.values() if i]
        v = D.CONFIG[KEY[k]] + s.bonus[k] + sum(D.ITEMS[i].get("stats", {}).get(k, 0) for i in act)
        if k == "a":
            if s.buff["harmony"] > 0: v += 10                  # 하모니: W 피해에 맞은 동안만
            for w in ("적안_weapon", "적안_suit"):
                if s.has(w) and s.stat("h") >= 40: v += D.FX["red_eye_speed"]
            if s.eq["weapon"] == "웃음_weapon": v += 3 * s.laugh
            if s.buff["slow"] > 0: v -= 1
            if s.eq["suit"] == "붉은 흉터_suit": v = rnd(v * 1.3)
        return v

    max_hp = property(lambda s: s.stat("h"))
    max_sp = property(lambda s: s.stat("s"))
    speed = property(lambda s: s.stat("a"))
    cap = property(lambda s: D.CONFIG["bag"] + s.bosses)
    used = property(lambda s: sum(size(i) for i in s.bag))

    def say(s, t): s.log.append(t)

    def has(s, k):
        """gift는 가방에 있으면, weapon/suit는 착용 중일 때만 능력이 켜진다."""
        return k in s.bag if D.ITEMS[k]["slot"] == "gift" else k in s.eq.values()

    def heal_hp(s, n, why="", quiet=False):
        if s.has("미미크리_gift"): n = rnd(n * 1.05)
        old = s.hp
        s.hp = min(s.max_hp, s.hp + n)
        if s.hp > old and not quiet: s.say("%s체력 +%d" % (why, s.hp - old))

    def heal_sp(s, n, why=""):
        old = s.sp
        s.sp = min(s.max_sp, s.sp + n)
        if s.sp > old: s.say("%s정신력 +%d" % (why, s.sp - old))

    def _pcheck(s):
        if s.sp <= 0 and s.panic_turns == 0 and not s.warp and s.hp > 0: s.panic()

    def _chg(s, fn):
        """능력치가 바뀌는 동작. 최대치가 오른 만큼 현재치도 오르고, 내려가면 잘라냄."""
        oh, os_ = s.max_hp, s.max_sp
        fn()
        s.hp = min(s.max_hp, s.hp + max(0, s.max_hp - oh))
        s.sp = min(s.max_sp, s.sp + max(0, s.max_sp - os_))

    def res(s, t):
        i = s.eq["suit"]
        return D.ITEMS[i].get("res", {}).get(t, 1.0) if i else 1.0

    def weapon(s):
        i = s.eq["weapon"]
        return D.ITEMS[i]["dmg"] if i else D.CONFIG["unarmed"]

    def basic(s):
        """상자/이벤트에서 나올 '기본' 아이템. 이미 가진 것은 제외(모두 가졌으면 전체)."""
        owned = set(s.bag) | {i for i in s.eq.values() if i}
        pool = [k for k, v in D.ITEMS.items() if v["source"] == "기본"]
        return [k for k in pool if k not in owned] or pool

    def boss_drop(s):
        owned = set(s.bag) | {i for i in s.eq.values() if i}
        pool = [k for k, v in D.ITEMS.items() if v["source"] == "보스" and v.get("abn") == s.last_boss and k not in owned]
        s.drops = pool                            # 해당 환상체의 장비를 한 번에 모두 지급
        if pool: s.say("%s의 장비를 모두 얻는다." % s.last_boss)
        s.next_drop()

    def draw(s):
        """'기본' 아이템 중 하나를 층별 등급 확률로 뽑는다."""
        odds, by = grade_odds(s.floor), {g: [i for i in s.basic() if D.ITEMS[i]["grade"] == g] for g in D.GRADES}
        gs = [g for g in D.GRADES if by[g]]
        w = [odds[D.GRADES.index(g)] for g in gs]
        return random.choice(by[random.choices(gs, w)[0]] if sum(w) > 0 else s.basic())

    # ---- 패닉: 정신력이 0이 되면, 가장 높은 스탯에 따라 달라짐 ----
    def panic_type(s):
        h, sv, a = s.stat("h"), s.stat("s"), s.stat("a")
        m = max(h, sv, a)   # 동률: 체력 > 정신력 > 속도
        return "h" if h == m else "s" if sv == m else "a"

    def panic_info(s):
        return {"h": "%d턴간 기본 공격만 가능" % D.CONFIG["panic_turns"], "s": "즉시 사망", "a": "층 시작점으로 이동"}[s.panic_type()]

    def panic(s):
        t = s.panic_type()
        s.say("정신력이 바닥났다. 패닉!")
        if t == "s": s.say("공포에 짓눌려 스스로 목숨을 끊었다…"); s.hp = 0
        elif t == "h": s.panic_turns = D.CONFIG["panic_turns"]; s.say("%d턴 동안 행동을 정하지 못하고 기본 공격만 한다." % s.panic_turns)
        else: s.warp = True

    def recover(s):
        s.panic_turns = 0
        s.sp = max(1, min(s.max_sp, rnd(s.max_sp * D.CONFIG["panic_recover"])))

    def check(s):
        """피해 후 상태 확인. 흐름이 끝났으면 True."""
        if s.hp <= 0: s.die(); return True
        if s.warp:
            s.warp, s.foes, s.room, s.p_ready, s.shield = False, [], 0, False, 0
            s.recover()
            s.say("정신없이 달아나 %d층의 시작점으로 돌아왔다." % s.floor)
            s.next_rooms()
            return True
        return False

    # ---- 피해 ----
    def take(s, t, amt):
        m, dh, ds = s.res(t), 0, 0
        if t == "r": dh = amt * m
        elif t == "w": ds = amt * m
        elif t == "b": dh = ds = amt * m
        elif t == "p": dh = s.max_hp * amt / 100 * m
        dh, ds = rnd(dh), rnd(ds)
        v, note = (ds if t == "w" else dh), ""
        if s.eq["suit"] == "실낙원_suit" and 0 < v <= (10 if s.has("실낙원_gift") else 5):
            dh = ds = v = 0
            note = " (면역)"
        if s.shield > 0 and (dh > 0 or ds > 0):          # 보호막: 모든 피해 유형을 막음
            ab = 0
            for k in ("h", "s"):
                x = min(s.shield, dh if k == "h" else ds)
                if x > 0:
                    s.shield -= x
                    ab += x
                    dh, ds = (dh - x, ds) if k == "h" else (dh, ds - x)
            note += " (보호막 -%d)" % ab
            v = ds if t == "w" else dh
        s.hp = min(s.max_hp, s.hp - dh)
        s.sp = max(0, min(s.max_sp, s.sp - ds))
        r = ["체력 %+d" % -dh] if dh else []
        r += ["정신력 %+d" % -ds] if ds else []
        s.say("%s %s%s → %s%s" % (t.upper(), amt, " (×%s)" % m if m != 1 else "", " ".join(r) or "피해 없음", note))
        if s.hp > 0 and v > 0:
            if t in "rb" and s.eq["suit"] == "참회_suit" and random.random() < 0.05: s.heal_sp(10, "참회 — ")
            if t == "w" and s.has("하모니_gift"):
                s.heal_sp(rnd(ds * 0.2), "하모니 — ")
                if s.buff["harmony"] == 0: s.say("하모니 — 속도 +10 (%d턴)" % D.FX["harmony_turns"])
                s.buff["harmony"] = D.FX["harmony_turns"]
            if s.eq["weapon"] == "검열삭제_weapon": s.heal_hp(rnd(v * 0.4), "검열삭제 — ")
        s._pcheck()

    def p_attack(s, target=None, special=False):
        wk, suit = s.eq["weapon"], s.eq["suit"]
        targets = list(s.foes) if wk in D.AOE_WEAPONS else [target if target in s.foes else s.foes[0]]   # 전체 공격 무기는 모든 적
        t, lo, hi, mode = dmg_parse(s.weapon())
        if mode == "all": types = list(t)                       # 황혼: r,w,b,p 전부로 피해
        elif mode == "alt": types = [t[s.hits % len(t)]]
        elif len(t) > 1: types = [random.choice(t)]
        else: types = [t]
        s.hits += 1
        if s.buff["atk"] > 0: hi += 5                           # 골드러시: 최대 공격력 +5
        s.buff = {k: max(0, v - 1) for k, v in s.buff.items()}
        a = random.randint(lo, hi)
        if wk == "마탄_weapon": a += 3 * (s.has("마탄_gift") + (suit == "마탄_suit"))
        m = 2.0 if special else 1.0                              # 특수 공격: 피해 2배
        if wk == "하모니_weapon" and s.hp >= s.max_hp * 0.1:
            s.hp -= rnd(s.hp * 0.1)
            m *= 1.3
            s.say("하모니 — 체력을 소모해 공격력 30% 증가")
        if wk == "붉은 흉터_weapon" and s.hp <= s.max_hp * 0.5: m *= 1.5
        if suit == "황혼_suit": m *= 1 + min(1.0, max(0.0, (1 - s.hp / s.max_hp) / 0.5))
        if wk == "검열삭제_weapon": amts = [a // 2, a - a // 2]     # 피해를 두 번에 나눠서
        elif wk == "유스티티아_weapon": amts = [a] + [random.randint(lo, hi) for _ in range(4)]   # 5번 공격
        else: amts = [a]
        total = 0
        for e in targets:
            out, sub_ = [], 0
            for x in amts:
                for ty in types:
                    r = e.get("res", {}).get(ty, 1.0)               # 램프: 취약(배율 2.0)
                    v = rnd((e["max"] * x / 100 if ty == "p" else x) * m * r)   # 적은 타입과 무관하게 체력만 깎임
                    if v < 1 and x > 0 and r > 0 and m > 0: v = 1
                    e["hp"] -= v
                    sub_ += v
                    out.append("%s%d" % (ty.upper(), v))
            total += sub_
            s.say("%s에게 %s → 총 %d" % (e["name"], " ".join(out), sub_))
        if wk == "미미크리_weapon": s.heal_hp(rnd(total * 0.25), "미미크리 — ")
        if wk == "비명쐐기_weapon" and s.max_hp <= 60 and s.max_sp <= 60 and random.random() < 0.5:
            s.sp = max(0, s.sp - 5)
            s.say("비명쐐기 — 정신력 -5")
            s._pcheck()
        for e in targets:
            if wk == "램프_weapon" and random.random() < 0.25:
                e.setdefault("res", {})["b"] = 2.0
                s.say("램프 — %s이(가) B 피해에 취약해졌다." % e["name"])
        if wk == "골드러시_weapon" and random.random() < 0.1:
            s.buff.update(atk=5, slow=10)
            s.say("골드러시 — 5턴간 최대 공격력 +5, 10턴간 속도 -1")
        if wk in ("웃음_weapon", "실낙원_weapon"):
            n = D.FX["laugh_slow" if wk == "웃음_weapon" else "eden_slow"]
            for e in targets: e["spd"] = max(1, e["spd"] - n)
            s.say("%s — 적 속도 -%d" % (D.ITEMS[wk]["name"], n))
        if wk == "실낙원_weapon":
            s.heal_hp(D.FX["eden_heal"])
            s.heal_sp(D.FX["eden_heal"])
        if wk != "실낙원_weapon": s.heal_hp(D.CONFIG["regen"], quiet=True)   # 턴당 기본 체력 재생 (실낙원 무기는 막음)
        s.cd = D.CONFIG["special_cd"] if special else max(0, s.cd - 1)
        if special and wk == "실낙원_weapon":
            s.shield = max(s.shield, 25)
            s.say("실낙원 — 모든 피해를 막는 보호막 25 생성")

        s.reap()

    def reap(s):
        """체력이 0 이하가 된 적을 처치 처리 (웃음 누적·회복, 보스 기록)."""
        for e in [e for e in s.foes if e["hp"] <= 0]:
            s.foes.remove(e)
            s.kills += 1
            s.say("%s을(를) 쓰러뜨렸다!" % e["name"])
            if e["boss"]: s.boss_killed = e
            if s.eq["weapon"] == "웃음_weapon" and s.laugh < 10:
                s.laugh += 1
                s.say("웃음 — 이 무기를 든 동안 속도 +3 (누적 %d회)" % s.laugh)
            if s.eq["suit"] == "웃음_suit": s.heal_hp(D.FX["laugh_suit_heal"], "웃음 — ")

    def e_attack(s, e):
        t, a = e["atk"]
        s.say("%s의 공격!" % e["name"])
        s.take(t, a)

    # ---- 전투 (행동 게이지, 적 여러 명) ----
    def tick(s):
        """플레이어와 모든 적 중 게이지가 가장 먼저 차는 쪽까지 시간을 진행. 동시면 플레이어 우선."""
        G, ps = D.CONFIG["gauge"], max(1, s.speed)
        cand = [("p", max(0, (G - s.pg) / ps))] + [(i, max(0, (G - e["g"]) / max(1, e["spd"]))) for i, e in enumerate(s.foes)]
        who, t = min(cand, key=lambda x: x[1])
        s.pg += ps * t
        for e in s.foes: e["g"] += max(1, e["spd"]) * t
        if who == "p":
            s.pg -= G
            return "p"
        s.foes[who]["g"] -= G
        return who

    def battle(s, boss):
        src = D.BOSSES if boss else D.ENEMIES
        pool = [e for e in src if e["min_floor"] <= s.floor] or src
        n = 1 if boss else random.randint(*D.CONFIG["enemy_count"])
        k = 1 + (s.floor - 1) * D.CONFIG["floor_scale"]
        s.foes = []
        for i in range(n):
            b = random.choice(pool)
            t, a = b["atk"]
            hp = rnd(b["hp"] * k)
            name = b["name"] + (" " + "ABCDE"[i] if n > 1 else "")
            s.foes.append(dict(name=name, hp=hp, max=hp, spd=b["speed"], g=0.0, atk=(t, a if t == "p" else rnd(a * k)), boss=boss))
        s.pg, s.p_ready, s.cd, s.shield = 0.0, False, 0, 0
        s.say("%s%s이(가) 나타났다!" % ("보스 " if boss else "", ", ".join(e["name"] for e in s.foes)))
        s.run()

    def run(s):
        """게이지가 찰 때까지 진행. 플레이어 차례가 되면 행동 선택을 기다린다."""
        while True:
            who = s.tick()
            if who != "p":
                s.e_attack(s.foes[who])
                if s.check(): return
            elif s.panic_turns > 0:
                s.say("패닉 — 기본 공격만 한다.")
                s.p_attack()
                s.panic_turns -= 1
                if s.panic_turns == 0: s.recover(); s.say("정신을 되찾았다.")
                if s.hp <= 0: return s.die()
                if not s.foes: return s.win()
                if s.check(): return
            else:
                s.p_ready = True
                s.menu()
                return

    def menu(s):
        sp = "특수 공격 (피해 2배)" if s.cd == 0 else "특수 공격 — 쿨타임 %d턴" % s.cd
        s.actions = [("공격", lambda: s.choose(False)), (sp, lambda: s.choose(True))]

    def choose(s, special):
        if special and s.cd > 0: return s.say("특수 공격은 쿨타임이 %d턴 남았다." % s.cd)
        if len(s.foes) == 1 or s.eq["weapon"] in D.AOE_WEAPONS: return s.act(None, special)
        s.actions = [("대상: %s (체력 %d/%d)" % (e["name"], e["hp"], e["max"]), lambda e=e: s.act(e, special)) for e in s.foes] + [("취소", s.menu)]

    def act(s, target, special):
        s.p_ready = False
        if special: s.say("특수 공격!")
        s.p_attack(target, special)
        if s.hp <= 0: return s.die()
        if not s.foes: return s.win()
        if s.check(): return
        s.run()

    def win(s):
        e, s.boss_killed = s.boss_killed, None
        s.foes, s.p_ready, s.shield = [], False, 0
        if s.warp:
            s.warp = False
            s.recover()
        if e:
            s.bosses += 1
            s.last_boss = e["name"]
            s.floor += 1
            s.room = 0
            s.heal_hp(rnd(s.max_hp * D.CONFIG["boss_heal"]))
            s.sp = min(s.max_sp, s.sp + rnd(s.max_sp * D.CONFIG["boss_heal"]))
            s.say("%d층으로 내려간다. 가방이 1칸 늘었다. (%d칸)" % (s.floor, s.cap))
            s.say("강화할 스탯을 하나 고르자.")
            n = D.CONFIG["boss_stat"]
            s.actions = [("%s +%d" % (LABEL[k], n), lambda k=k: s.pick_stat(k)) for k in "hsa"]
            return
        s.cont()

    def pick_stat(s, k):
        n = D.CONFIG["boss_stat"]
        s._chg(lambda: s.bonus.__setitem__(k, s.bonus[k] + n))
        s.say("%s +%d" % (LABEL[k], n))
        s.boss_drop()

    def die(s):
        s.say("쓰러졌다…")
        s.foes, s.p_ready = [], False
        s.actions = [("처음부터 다시 시작 (%d층 · 처치 %d)" % (s.floor, s.kills), lambda: setattr(s, "restart", True))]

    # ---- 가방 / 장비 ----
    def give(s, i):
        """획득. 가방이 가득 차 있으면 선택지를 띄우고 True 반환."""
        slot = D.ITEMS[i]["slot"]
        s.say("[%s · %s] 획득. %s" % (SLOT[slot], title(i), describe(i)))
        if slot in s.eq and s.eq[slot] is None:
            s._chg(lambda: s.eq.__setitem__(slot, i))
            s.say("비어 있던 칸에 바로 착용했다.")
            return False
        if s.used + size(i) <= s.cap:
            s._chg(lambda: s.bag.append(i))
            return False
        s.pending = i
        s.say("가방이 가득 찼다. (%d/%d) 비워야 넣을 수 있다." % (s.used, s.cap))
        s.actions = [("가방을 정리한다", lambda: setattr(s, "bag_req", True)), ("획득을 포기한다", s.drop_pending)]
        return True

    def drop_pending(s):
        s.say("[%s]을(를) 두고 간다." % title(s.pending))
        s.pending = None
        s.cont()

    def _try_pending(s):
        if s.pending and s.used + size(s.pending) <= s.cap:
            i, s.pending = s.pending, None
            s._chg(lambda: s.bag.append(i))
            s.say("[%s]을(를) 가방에 넣었다." % title(i))
            s.cont()

    def _lock(s):
        if s.foes: s.say("전투 중에는 가방을 정리할 수 없다.")
        return bool(s.foes)

    def equip(s, idx):
        if s._lock(): return
        i = s.bag[idx]
        slot = D.ITEMS[i]["slot"]
        cur = s.eq.get(slot)
        if slot not in s.eq: return s.say("ego gift는 착용하지 않고 가방에 두면 효과가 적용된다.")
        if s.used - size(i) + (size(cur) if cur else 0) > s.cap: return s.say("가방 공간이 부족하다.")
        def f():
            s.bag.pop(idx)
            s.eq[slot] = i
            if cur: s.bag.append(cur)
        s._chg(f)
        s.say("[%s] 착용." % title(i))

    def unequip(s, slot):
        if s._lock(): return
        i = s.eq[slot]
        if i is None: return
        if s.used + size(i) > s.cap: return s.say("가방 공간이 부족하다.")
        def f():
            s.eq[slot] = None
            s.bag.append(i)
        s._chg(f)
        s.say("[%s] 해제." % title(i))

    def discard(s, idx):
        if s._lock(): return
        i = s.bag[idx]
        s._chg(lambda: s.bag.pop(idx))
        s.say("[%s]을(를) 버렸다." % title(i))
        s._try_pending()

    def discard_eq(s, slot):
        if s._lock() or s.eq[slot] is None: return
        i = s.eq[slot]
        s._chg(lambda: s.eq.__setitem__(slot, None))
        s.say("[%s]을(를) 버렸다." % title(i))
        s._try_pending()

    # ---- 방 진행 ----
    def cont(s):
        if s.drops: return s.next_drop()          # 보스 장비가 남아 있으면 이어서 지급
        s.actions = [("계속", s.next_rooms)]

    def next_drop(s):
        while s.drops:
            if s.give(s.drops.pop(0)): return     # 가방이 가득 차면 선택지를 띄우고, 해결 후 cont() 가 이어서 지급
        s.cont()

    def next_rooms(s):
        s.foes = []
        if s.room >= D.CONFIG["rooms_per_boss"]:
            s.say("거대한 문이 앞을 막고 있다.")
            s.actions = [("보스 방으로 들어간다", lambda: s.enter("boss"))]
            return
        w = D.CONFIG["room_weights"]
        rooms = [random.choices(list(w), list(w.values()))[0] for _ in range(random.randint(1, 2))]
        names = dict(battle="전투의 기운이 느껴지는 방", chest="무언가 반짝이는 방", event="수상한 기척이 있는 방")
        s.say("갈림길이다. 어느 방으로 갈까?" if len(rooms) > 1 else "앞에 방이 하나 있다.")
        s.actions = [(names[t], lambda t=t: s.enter(t)) for t in rooms]

    def enter(s, t):
        if t != "boss": s.room += 1
        if s.eq["suit"] == "웃음_suit": s.heal_hp(D.FX["laugh_suit_heal"], "웃음 — ")
        {"battle": lambda: s.battle(False), "boss": lambda: s.battle(True), "chest": s.chest, "event": s.event}[t]()

    def chest(s):
        s.say("상자를 열었다.")
        if not s.give(s.draw() if D.CONFIG["grade_in_chest"] else random.choice(s.basic())): s.cont()

    def event(s):
        pool = [e for e in D.EVENTS if not (e.get("once") and e["id"] in s.done)] or D.EVENTS
        ev = random.choice(pool)
        s.done.add(ev["id"])
        s.say(ev["text"])
        s.actions = [(c["label"], lambda c=c: s.apply(c["fx"])) for c in ev["choices"]]

    def apply(s, fx):
        for f in fx:
            k = f[0]
            if k == "say": s.say(f[1])
            elif k == "take": s.take(f[1], f[2])
            elif k == "heal_hp": s.hp = min(s.max_hp, s.hp + f[1]); s.say("체력 +%d" % f[1])
            elif k == "heal_sp": s.sp = min(s.max_sp, s.sp + f[1]); s.say("정신력 +%d" % f[1])
            elif k in ("give", "give_random"):
                if s.give(f[1] if k == "give" else s.draw()): return
            if s.check(): return
        s.cont()
