"""한글 폰트 서브셋 생성 (웹에서 글자가 깨질 때 / 새 글자를 추가했을 때 다시 실행)
사용법:  python make_font.py 원본폰트.ttf          (ttc 면 --index N 추가)
프로젝트(.py, .csv)에서 쓰는 글자 + 영문/숫자/기호 + 완성형 한글 2350자만 담아 assets/font.ttf 로 저장합니다.
필요: pip install fonttools
"""
import argparse
import glob
import os
from fontTools import subset
from fontTools.ttLib import TTFont

ap = argparse.ArgumentParser()
ap.add_argument("src")
ap.add_argument("--index", type=int, default=0, help=".ttc 안에서 사용할 글꼴 번호")
a = ap.parse_args()

here = os.path.dirname(os.path.abspath(__file__))
chars = {chr(c) for c in range(0x20, 0x7F)}
for b1 in range(0xB0, 0xC9):                 # KS X 1001 한글 2350자
    for b2 in range(0xA1, 0xFF):
        try: chars.add(bytes([b1, b2]).decode("euc-kr"))
        except UnicodeDecodeError: pass
for p in glob.glob(os.path.join(here, "*.py")) + glob.glob(os.path.join(here, "*.csv")):
    chars |= set(open(p, encoding="utf-8-sig").read())   # 프로젝트에서 실제 쓰는 글자
chars -= {"\n", "\r", "\t"}

opt = subset.Options()
opt.layout_features, opt.hinting, opt.notdef_outline, opt.name_IDs = [], False, True, ["*"]
font = TTFont(a.src, fontNumber=a.index)
sub = subset.Subsetter(opt)
sub.populate(text="".join(sorted(chars)))
sub.subset(font)
os.makedirs(os.path.join(here, "assets"), exist_ok=True)
out = os.path.join(here, "assets", "font.ttf")
font.save(out)
print("글자 %d개 → %s (%.1f MB)" % (len(chars), out, os.path.getsize(out) / 1e6))
