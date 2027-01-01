#!/usr/bin/env python3
"""Đổi các bài của một ngày sang bản KHÔNG link Shopee (kênh chưa được Shopee Affiliate duyệt).
  bo_link.py 2027-01-02        bỏ link, cất bản gốc vào ban-co-link-<ngày>.json
  bo_link.py 2027-01-02 --lai  gắn lại bản có link"""
import json
import pathlib
import re
import sys

D = pathlib.Path(__file__).resolve().parent
ngay, lai = sys.argv[1], "--lai" in sys.argv
p, cat = D / "lich.json", D / f"ban-co-link-{ngay}.json"
lich, so = json.loads(p.read_text("utf-8")), json.loads((D / "da-dang.json").read_text("utf-8"))
goc = {b["id"]: b for b in json.loads(cat.read_text("utf-8"))} if cat.exists() else {}
for b in lich:
    if not b["id"].startswith(ngay) or any(k.startswith(b["id"] + "/") for k in so):
        continue
    if lai:
        b["mang"] = goc[b["id"]]["mang"] if b["id"] in goc else b["mang"]
        continue
    if "shopee.vn" not in json.dumps(b["mang"]):
        continue
    goc[b["id"]] = json.loads(json.dumps(b))
    for m, n in b["mang"].items():
        n.pop("binh_luan", None)
        dong = [d for d in n["mo_ta"].split("\n") if "shopee.vn" not in d and not re.match(r"(Link Má để|Bấm link)", d)]
        n["mo_ta"] = "\n".join(dong).replace(" · link tiếp thị liên kết", "").replace(" Link trên là link tiếp thị liên kết.", "")
        rieng = b["mang"].get("yt", {}).get("video")
        if rieng:
            n["video"] = rieng  # bản -yt không nói "link ở bình luận"
        else:
            print(f"{b['id']}/{m}: CHƯA có bản video không nhắc link")
        if re.search(r"shopee\.vn|\blink\b|tiếp thị", n["mo_ta"], re.I):
            sys.exit(f"{b['id']}/{m}: mô tả còn nhắc link, sửa tay")
    print("bỏ link", b["id"])
if not lai and goc:
    cat.write_text(json.dumps(list(goc.values()), ensure_ascii=False, indent=1) + "\n", "utf-8")
p.write_text(json.dumps(lich, ensure_ascii=False, indent=1) + "\n", "utf-8")
