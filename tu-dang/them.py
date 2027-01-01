#!/usr/bin/env python3
"""Thêm 1 bài vào lịch từ caption của Quản Lý Kênh.
  them.py <n> <giờ, ví dụ 2027-01-05T19:30:00+07:00> [fb,yt]
Link lấy từ link-subid.json (đếm được click từng món), không dùng link cũ trong caption."""
import json
import pathlib
import re
import shutil
import sys

GOC = pathlib.Path(__file__).resolve().parent.parent
AFF = pathlib.Path("/mnt/project-files/affiliate")
# Video mẹo dùng link của món nào
MON = {"meo-san-rit": "uniq", "meo-lau-nha": "uniq"}
LINK = re.compile(r"https://s\.shopee\.vn/\w+")


def main(n, gio, mang="fb,yt"):
    ds = json.loads((AFF / "video-thu-mon/caption-thu-mon.json").read_text("utf-8"))
    c = next(x for x in ds if str(x["n"]) == n)
    link = json.loads((AFF / "nghien-cuu-san-pham/link-subid.json").read_text("utf-8")).get(MON.get(c["id"], c["id"]), {})

    def thay(chu, m):
        if LINK.search(chu) and m not in link:
            sys.exit(f"{c['id']}: chưa có link Sub_id cho {m}")
        return LINK.sub(link.get(m, ""), chu)

    nguon = AFF / c["video"]
    dich = GOC / "video" / nguon.name
    shutil.copyfile(nguon, dich)
    bai = {"id": f"{gio[:10]}-{c['id']}", "gio": gio, "video": f"video/{dich.name}", "mang": {}}
    if "fb" in mang.split(","):
        bai["mang"]["fb"] = {"mo_ta": thay(c["fb"], "fb"), "binh_luan": thay(c["cm"], "fb")}
    if "yt" in mang.split(","):
        bai["mang"]["yt"] = {"tieu_de": c["yt"], "mo_ta": thay(c["yd"], "yt")}
        if c.get("video_yt"):  # bản riêng cho YouTube
            rieng = AFF / c["video_yt"]
            shutil.copyfile(rieng, GOC / "video" / rieng.name)
            bai["mang"]["yt"]["video"] = f"video/{rieng.name}"
    p = GOC / "tu-dang/lich.json"
    lich = json.loads(p.read_text("utf-8"))
    if any(b["id"] == bai["id"] for b in lich):
        sys.exit(f"{bai['id']} đã có trong lịch")
    p.write_text(json.dumps(lich + [bai], ensure_ascii=False, indent=1) + "\n", "utf-8")
    print("đã thêm", bai["id"])


main(*sys.argv[1:])
