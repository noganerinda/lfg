import asyncio
import pygame
import data as D
from core import Game, SLOT, title, describe, special, size, LABEL

W, H = 800, 600
BG, PANEL, INK, SUB = (20, 24, 30), (30, 37, 46), (222, 230, 226), (140, 158, 152)
ACC, RED, WHT, VIO = (79, 179, 169), (190, 62, 78), (205, 208, 220), (120, 80, 150)
ROWS = 9

pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption(D.CONFIG["title"])


def font(n):
    try:  # 한글 폰트: assets/font.ttf 를 넣어두면 웹(pygbag)에서도 한글이 보입니다
        return pygame.font.Font("assets/font.ttf", n)
    except Exception:
        return pygame.font.SysFont("malgungothic,applegothic,notosanscjkkr,nanumgothic", n)


F, FS, FL = font(18), font(15), font(30)


def wrap(text, f, width):
    lines, cur = [], ""
    for ch in text:
        if f.size(cur + ch)[0] > width: lines.append(cur); cur = ch
        else: cur += ch
    return lines + [cur]


def txt(s, f, c, x, y): screen.blit(f.render(s, True, c), (x, y))


def bar(x, y, w, v, m, c, label=None, h=20):
    pygame.draw.rect(screen, PANEL, (x, y, w, h), border_radius=4)
    pygame.draw.rect(screen, c, (x, y, int(w * max(0, min(v, m)) / max(1, m)), h), border_radius=4)
    if label: txt("%s %d/%d" % (label, max(0, v), m), FS, INK, x + 8, y + 1)


def draw_main(g):
    where = "보스 방" if any(e["boss"] for e in g.foes) else "%d/%d번째 방" % (g.room, D.CONFIG["rooms_per_boss"])
    txt("%d층 · %s" % (g.floor, where), F, INK, 20, 14)
    if g.panic_turns: txt("패닉 %d턴" % g.panic_turns, F, RED, 380, 14)
    if g.shield: txt("보호막 %d" % g.shield, F, ACC, 250, 14)
    bar(20, 44, 460, g.hp, g.max_hp, RED, "체력")
    bar(20, 72, 460, g.sp, g.max_sp, WHT, "정신력")
    G = D.CONFIG["gauge"]
    y = 100
    if g.foes:
        bar(20, y, 460, G if g.p_ready else g.pg, G, ACC, h=8)
        y += 14
        for e in g.foes:
            t, a = e["atk"]
            vul = ",".join(k.upper() for k, x in e.get("res", {}).items() if x > 1)
            txt("%s · 공격 %s %s · 속도 %d%s" % (e["name"], t.upper(), a, e["spd"], " · 취약 " + vul if vul else ""), FS, INK, 20, y)
            bar(20, y + 20, 460, e["hp"], e["max"], VIO, "체력", h=18)
            bar(20, y + 40, 460, e["g"], G, SUB, h=5)
            y += 52
    ftop = y + 6 if g.foes else 108
    pygame.draw.rect(screen, PANEL, (510, 14, 276, 380), border_radius=6)
    y = 24
    for slot in ("weapon", "suit"):
        i = g.eq[slot]
        txt(SLOT[slot], FS, SUB, 524, y)
        txt(("%s [%s]" % (title(i), D.ITEMS[i]["grade"])) if i else "비어 있음", F, INK if i else SUB, 524, y + 20)
        if i:
            for n, ln in enumerate(wrap(describe(i), FS, 246)): txt(ln, FS, ACC, 524, y + 46 + n * 20)
        y += 100
    txt("스탯 (장비·가방 적용)", FS, SUB, 524, 232)
    txt("체력 %d · 정신력 %d · 속도 %d" % (g.max_hp, g.max_sp, g.speed), FS, INK, 524, 254)
    txt("패닉 시: " + g.panic_info(), FS, ACC, 524, 278)
    r = pygame.Rect(524, 340, 248, 40)
    pygame.draw.rect(screen, ACC if r.collidepoint(pygame.mouse.get_pos()) else BG, r, border_radius=6)
    txt("가방 %d/%d  (B)" % (g.used, g.cap), F, INK, 538, 349)
    lines = []
    recent = g.log[-14:]
    for n, entry in enumerate(recent):
        lines += [(ln, n == len(recent) - 1) for ln in wrap(entry, F, 470)]
    nlines = max(3, (410 - ftop) // 26)
    for k, (ln, last) in enumerate(lines[-nlines:]):
        txt(ln, F, INK if last else SUB, 20, ftop + k * 26)
    return r


def bag_rows(g):
    return [("eq", "weapon"), ("eq", "suit")] + [("bag", n) for n in range(len(g.bag))]


def draw_bag(g, sel, scroll):
    pygame.draw.rect(screen, PANEL, (20, 14, 760, 396), border_radius=6)
    head = "가방 %d/%d" % (g.used, g.cap)
    if g.pending: head += "  —  넣을 아이템: %s (%d칸) · 버려서 공간을 만드세요" % (title(g.pending), size(g.pending))
    txt(head, F, ACC if g.pending else INK, 36, 24)
    rows, rects = bag_rows(g), []
    for n, row in enumerate(rows[scroll:scroll + ROWS]):
        r = pygame.Rect(32, 58 + n * 26, 736, 24)
        if row == sel: pygame.draw.rect(screen, ACC, r, border_radius=4)
        kind, k = row
        if kind == "eq":
            i = g.eq[k]
            s_ = "[착용] %s: %s" % (SLOT[k], ("%s [%s] %s" % (title(i), D.ITEMS[i]["grade"], describe(i))) if i else "비어 있음")
        else:
            i = g.bag[k]
            s_ = "%s [%s] · %d칸 · %s" % (title(i), D.ITEMS[i]["grade"], size(i), describe(i))
        txt(wrap(s_, FS, 716)[0], FS, BG if row == sel else INK, 40, 60 + n * 26)
        rects.append((r, row))
    if sel:
        i = g.eq[sel[1]] if sel[0] == "eq" else (g.bag[sel[1]] if sel[1] < len(g.bag) else None)
        if i:
            sp = special(i)
            d = "%s · %s · 환상체: %s · %s%s" % (title(i), D.ITEMS[i]["grade"], D.ITEMS[i].get("abn", "-"), describe(i), (" ※ " + sp) if sp else "")
            for n, ln in enumerate(wrap(d, FS, 716)[:4]): txt(ln, FS, ACC, 40, 300 + n * 20)
    if g.log: txt(g.log[-1], FS, SUB, 36, 384)
    return rects


def bag_actions(g, sel):
    acts = []
    if sel:
        kind, k = sel
        if kind == "eq" and g.eq[k]:
            acts += [("해제", lambda: g.unequip(k)), ("버리기", lambda: g.discard_eq(k))]
        elif kind == "bag" and k < len(g.bag):
            if D.ITEMS[g.bag[k]]["slot"] in g.eq: acts.append(("착용", lambda: g.equip(k)))
            acts.append(("버리기", lambda: g.discard(k)))
    return acts + [("닫기", None)]


async def main():
    g, clock, bag_open, sel, scroll = None, pygame.time.Clock(), False, None, 0
    bag_btn, rowrects = pygame.Rect(0, 0, 0, 0), []
    while True:
        if g and g.bag_req: bag_open, g.bag_req = True, False
        acts = (bag_actions(g, sel) if bag_open else g.actions) if g else []
        rects = [pygame.Rect(20, 420 + i * 50, 760, 42) for i in range(len(acts))]
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT: return
            pick = None
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1:
                if g is None: g = Game(); continue
                if bag_open:
                    for r, row in rowrects:
                        if r.collidepoint(ev.pos): sel = row
                elif bag_btn.collidepoint(ev.pos): bag_open, sel, scroll = True, None, 0
                pick = next((i for i, r in enumerate(rects) if r.collidepoint(ev.pos)), None)
            elif ev.type == pygame.MOUSEWHEEL and bag_open: scroll -= ev.y
            elif ev.type == pygame.KEYDOWN:
                if g is None and ev.key in (pygame.K_RETURN, pygame.K_SPACE): g = Game(); continue
                if g and ev.key == pygame.K_b: bag_open, sel, scroll = not bag_open, None, 0
                elif g and pygame.K_1 <= ev.key <= pygame.K_9: pick = ev.key - pygame.K_1
            if g and pick is not None and pick < len(acts):
                fn, had = acts[pick][1], g.pending
                if bag_open:
                    if fn is None: bag_open = False
                    else:
                        fn(); sel = None
                        if had and g.pending is None: bag_open = False
                else:
                    fn()
                if g.restart: g, bag_open = None, False
        screen.fill(BG)
        if g is None:
            t = FL.render(D.CONFIG["title"], True, INK)
            screen.blit(t, ((W - t.get_width()) // 2, 230))
            s_ = F.render("클릭하거나 Enter 를 눌러 시작", True, SUB)
            screen.blit(s_, ((W - s_.get_width()) // 2, 290))
        else:
            if bag_open:
                scroll = max(0, min(scroll, max(0, len(bag_rows(g)) - ROWS)))
                rowrects = draw_bag(g, sel, scroll)
            else:
                bag_btn = draw_main(g)
            for i, r in enumerate(rects):
                hot = r.collidepoint(pygame.mouse.get_pos())
                pygame.draw.rect(screen, ACC if hot else PANEL, r, border_radius=6)
                txt("%d  %s" % (i + 1, acts[i][0]), F, BG if hot else INK, r.x + 14, r.y + 10)
        pygame.display.flip()
        clock.tick(30)
        await asyncio.sleep(0)  # pygbag(웹)에서 필수


asyncio.run(main())
