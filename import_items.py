"""엑셀에서 저장한 CSV(아이템 표) → items_data.py 변환.
사용법:  python import_items.py items.csv
엑셀: 다른 이름으로 저장 > 'CSV UTF-8(쉼표로 분리)'
열 순서: 이름, 장비 유형, 등급, 스탯, 획득 방법, 환상체, 특수능력1, 특수능력2, (추가 열)
"""
import csv, io, pprint, re, sys

SRC = {"기본": "기본", "특정 이벤트에서 획득": "이벤트", "보스 처치": "보스"}
STAT = re.compile(r"^[hsa][+-]\d+(\s*,\s*[hsa][+-]\d+)*$")
TYPES = {"w/b": ("wb", "alt"), "랜덤한 속성": ("rwbp", "random"), "모든 속성": ("rwbp", "all"), "": ("r", "")}


def stats(s): return {k: int(v) for k, v in re.findall(r"([hsa])([+-]\d+)", s)}


def parse_dmg(s):
    m = re.match(r"^\s*([^\d]*?)\s*(\d+)(?:~(\d+))?\s*$", s)
    if not m: raise ValueError("무기 피해를 읽을 수 없음: " + s)
    typ, lo, hi = m.group(1), int(m.group(2)), int(m.group(3) or m.group(2))
    t, mode = (typ, "") if typ in ("r", "w", "b", "p") else TYPES[typ]
    return (t, lo, hi, mode) if mode else (t, lo, hi)


def main(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp949"):
        try: text = raw.decode(enc); break
        except UnicodeDecodeError: pass
    if text.count("?") > len(text) // 20: sys.exit("한글이 '?'로 깨져 있습니다. 'CSV UTF-8'로 다시 저장하세요.")
    items, rows = {}, list(csv.reader(io.StringIO(text)))[1:]
    for row in rows:
        if not row or not row[0].strip(): continue
        name, typ, grade, stat, src, abn, *extra = [c.strip() for c in (row + [""] * 9)[:9]]
        m = re.match(r"ego (gift|weapon|suit)\s*(?:,\s*(.+))?$", typ)
        if not m: sys.exit("장비 유형을 읽을 수 없음: %s / %s" % (name, typ))
        slot, kind = m.groups()
        if src not in SRC: print("경고: 알 수 없는 획득 방법 '%s' (%s)" % (src, name))
        it = dict(name=name, slot=slot)
        if kind: it["kind"] = kind
        it.update(grade=grade, abn=abn, source=SRC.get(src, src))
        st = stats(stat) if slot == "gift" else {}
        if slot == "suit": it["res"] = {k: float(v) for k, v in re.findall(r"([rwbp])\s*(-?[\d.]+)", stat)}
        if slot == "weapon": it["dmg"] = parse_dmg(stat)
        fx = []
        for c in extra:
            if not c: continue
            if STAT.match(c):  # 무기 등에 붙은 a+3 같은 값은 착용 중 스탯 보정으로 취급
                for k, v in stats(c).items(): st[k] = st.get(k, 0) + v
            else: fx.append(c)
        if st: it["stats"] = st
        if fx: it["fx"] = fx
        key = "%s_%s" % (name, slot)
        if key in items: sys.exit("중복된 아이템: " + key)
        items[key] = it
    head = "# 자동 생성 파일 — 직접 고치지 말고 items.csv 를 수정한 뒤 `python import_items.py items.csv` 를 다시 실행하세요.\n"
    open("items_data.py", "w", encoding="utf-8").write(head + "ITEMS = " + pprint.pformat(items, width=110, sort_dicts=False) + "\n")
    print("아이템 %d개 변환 완료 → items_data.py" % len(items))


main(sys.argv[1] if len(sys.argv) > 1 else "items.csv")
