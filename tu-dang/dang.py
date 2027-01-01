#!/usr/bin/env python3
"""Tự đăng video kênh Đi Chợ Online Giùm lên Facebook Reels và YouTube Shorts.

  dang.py thu       in ra bài sắp đăng, không gọi mạng
  dang.py kiem-tra  thử mã truy cập, xác nhận đúng trang/kênh, KHÔNG đăng
  dang.py dang      đăng các bài đã tới giờ

lich.json do người/Claude sửa. da-dang.json do chương trình ghi.
Mỗi bài được ghi "dang-gui" và lưu lên GitHub TRƯỚC khi gửi. Nếu máy chết giữa
chừng thì bài đó không tự gửi lại, để không bao giờ đăng trùng.
Nhật ký của kho công khai ai cũng đọc được: không in URL hay mã truy cập.
"""
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
import time

import requests

GOC = pathlib.Path(__file__).resolve().parent.parent
LICH = GOC / "tu-dang/lich.json"
SO = GOC / "tu-dang/da-dang.json"
CAU_HINH = json.loads((GOC / "tu-dang/cau-hinh.json").read_text("utf-8"))
GRAPH = "https://graph.facebook.com/v25.0"
TRE_TOI_DA = dt.timedelta(hours=6)  # quá 6 tiếng thì bỏ, không đăng dồn
TOI_DA_NGAY = 6  # chốt chặn mỗi mạng trong 24 giờ


class Loi(Exception):
    pass


def goi(ten, method, url, **kw):
    try:
        r = requests.request(method, url, timeout=kw.pop("timeout", 60), **kw)
    except requests.RequestException as e:
        raise Loi(f"{ten}: lỗi mạng {type(e).__name__}") from None
    if r.ok:
        return r
    try:
        e = r.json().get("error", {})
        if isinstance(e, dict):
            chi_tiet = f"{e.get('code')}/{e.get('error_subcode')} {e.get('message', '')}"
        else:
            chi_tiet = f"{e} {r.json().get('error_description', '')}"
    except ValueError:
        chi_tiet = ""
    raise Loi(f"{ten}: HTTP {r.status_code} {chi_tiet}"[:300])


def bi_mat(ten):
    v = os.environ.get(ten, "").strip()
    if not v:
        raise Loi(f"chưa có mã {ten} trong Secrets")
    return v


# ---------- Facebook ----------
class Facebook:
    MA = ("FB_PAGE_TOKEN",)

    def __init__(self):
        self.token = bi_mat("FB_PAGE_TOKEN")
        self.h = {"Authorization": f"Bearer {self.token}"}
        me = goi("FB xem trang", "GET", f"{GRAPH}/me", headers=self.h,
                 params={"fields": "id,name"}).json()
        if me["id"] != CAU_HINH["fb_page_id"]:
            raise Loi("mã Facebook KHÔNG phải của trang Đi Chợ Online Giùm, dừng lại")
        self.trang = me["id"]
        self.ten = me["name"]

    def dang(self, bai, video):
        d = goi("FB mở phiên", "POST", f"{GRAPH}/{self.trang}/video_reels",
                headers=self.h, json={"upload_phase": "start"}).json()
        vid = d["video_id"]
        with video.open("rb") as f:
            goi("FB tải video", "POST",
                f"https://rupload.facebook.com/video-upload/v25.0/{vid}",
                headers={"Authorization": f"OAuth {self.token}", "offset": "0",
                         "file_size": str(video.stat().st_size),
                         "Content-Type": "application/octet-stream"},
                data=f, timeout=600)
        goi("FB đăng", "POST", f"{GRAPH}/{self.trang}/video_reels", headers=self.h,
            data={"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED",
                  "description": bai["mo_ta"], "is_ai_generated": "true"})
        kq = {"id": vid, "link": f"https://www.facebook.com/reel/{vid}"}
        kq["trang_thai"] = self._cho(vid)
        if kq["trang_thai"] == "da-dang" and bai.get("binh_luan"):
            try:
                goi("FB bình luận", "POST", f"{GRAPH}/{vid}/comments", headers=self.h,
                    data={"message": bai["binh_luan"]})
            except Loi as e:
                kq["canh_bao"] = f"video đã lên nhưng thiếu bình luận link: {e}"
        return kq

    def _cho(self, vid):
        for _ in range(40):
            time.sleep(15)
            try:
                s = goi("FB trạng thái", "GET", f"{GRAPH}/{vid}", headers=self.h,
                        params={"fields": "status"}).json().get("status", {})
            except Loi:
                continue
            if s.get("publishing_phase", {}).get("status") == "complete":
                return "da-dang"
            if s.get("video_status") == "error":
                return "loi-xu-ly"
        return "chua-ro"


# ---------- YouTube ----------
class YouTube:
    API = "https://www.googleapis.com"
    MA = ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")

    def __init__(self):
        t = goi("YT lấy quyền", "POST", "https://oauth2.googleapis.com/token", data={
            "grant_type": "refresh_token", "client_id": bi_mat("YT_CLIENT_ID"),
            "client_secret": bi_mat("YT_CLIENT_SECRET"),
            "refresh_token": bi_mat("YT_REFRESH_TOKEN")}).json()["access_token"]
        self.h = {"Authorization": f"Bearer {t}"}
        ds = goi("YT xem kênh", "GET", f"{self.API}/youtube/v3/channels", headers=self.h,
                 params={"part": "snippet", "mine": "true"}).json().get("items", [])
        if [k["id"] for k in ds] != [CAU_HINH["yt_channel_id"]]:
            raise Loi("mã YouTube KHÔNG phải của kênh Đi Chợ Online Giùm, dừng lại")
        self.ten = ds[0]["snippet"]["title"]

    def dang(self, bai, video):
        meta = {"snippet": {"title": bai["tieu_de"], "description": bai["mo_ta"],
                            "categoryId": "24", "defaultLanguage": "vi"},
                "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False,
                           "containsSyntheticMedia": True}}
        r = goi("YT mở phiên", "POST", f"{self.API}/upload/youtube/v3/videos",
                params={"uploadType": "resumable", "part": "snippet,status"},
                headers={**self.h, "X-Upload-Content-Type": "video/mp4",
                         "X-Upload-Content-Length": str(video.stat().st_size)}, json=meta)
        with video.open("rb") as f:
            d = goi("YT tải video", "PUT", r.headers["Location"],
                    headers={**self.h, "Content-Type": "video/mp4"}, data=f, timeout=600).json()
        kq = {"id": d["id"], "link": f"https://www.youtube.com/shorts/{d['id']}",
              "trang_thai": "da-dang"}
        if d.get("status", {}).get("privacyStatus") != "public":
            kq["canh_bao"] = "YouTube để video ở chế độ không công khai"
        return kq


MANG = {"fb": Facebook, "yt": YouTube}


# ---------- Lịch ----------
VN = dt.timezone(dt.timedelta(hours=7))


def bo_link(n):
    """Mạng chưa được Shopee Affiliate duyệt (khong_link trong cau-hinh.json) thì đăng không link."""
    n.pop("binh_luan", None)
    dong = [d for d in n["mo_ta"].split("\n") if "shopee.vn" not in d and not d.startswith(("Link Má để", "Bấm link"))]
    n["mo_ta"] = "\n".join(dong).replace(" · link tiếp thị liên kết", "").replace(" Link trên là link tiếp thị liên kết.", "")
    if "shopee.vn" in n["mo_ta"] or "link" in n["mo_ta"].lower():
        raise Loi("mô tả còn nhắc link, sửa lại trong lich.json")


def doc_lich():
    ds = json.loads(LICH.read_text("utf-8"))
    thay = set()
    for b in ds:
        if b["id"] in thay:
            raise Loi(f"trùng id {b['id']} trong lịch")
        thay.add(b["id"])
        gio = dt.datetime.fromisoformat(b["gio"])
        if gio.tzinfo is None:
            raise Loi(f"{b['id']}: giờ thiếu múi giờ +07:00")
        b["_gio"] = gio
        if not set(b["mang"]) <= set(MANG):
            raise Loi(f"{b['id']}: mạng lạ")
        b["_video"] = {}
        for m, n in b["mang"].items():  # mạng có thể có "video" riêng, không thì dùng video chung
            ten = n.get("video", b["video"])
            video = (GOC / ten).resolve()
            if GOC not in video.parents or not video.is_file():
                raise Loi(f"{b['id']}/{m}: không thấy video {ten}")
            b["_video"][m] = video
        for m, n in b["mang"].items():
            if m in CAU_HINH.get("khong_link", []):
                bo_link(n)
            chu = " ".join(n.values()).lower()
            if " ai" not in chu:
                raise Loi(f"{b['id']}/{m}: caption thiếu câu báo làm bằng AI")
            if "shopee.vn" in chu and "tiếp thị liên kết" not in chu:
                raise Loi(f"{b['id']}/{m}: có link mà thiếu chữ 'tiếp thị liên kết'")
        if "yt" in b["mang"] and len(b["mang"]["yt"]["tieu_de"]) > 100:
            raise Loi(f"{b['id']}: tiêu đề YouTube quá 100 ký tự")
    return sorted(ds, key=lambda b: b["_gio"])


def doc_so():
    return json.loads(SO.read_text("utf-8")) if SO.exists() else {}


def luu_so(so, ghi_chu):
    SO.write_text(json.dumps(so, ensure_ascii=False, indent=1) + "\n", "utf-8")
    if not os.environ.get("GITHUB_ACTIONS"):
        return
    def git(*a, check=True):
        return subprocess.run(["git", *a], cwd=GOC, check=check).returncode
    git("add", str(SO))
    git("commit", "-qm", ghi_chu)
    for _ in range(4):
        if git("push", "-q", check=False) == 0:
            return
        git("pull", "-q", "--rebase")
    raise Loi("không lưu được sổ đăng bài lên GitHub, dừng để khỏi đăng trùng")


def can_dang(lich, so, now):
    for b in lich:
        for m in b["mang"]:
            if f"{b['id']}/{m}" not in so and b["_gio"] <= now <= b["_gio"] + TRE_TOI_DA:
                yield b, m


def chay_dang(now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    so, hong, ket_noi = doc_so(), 0, {}
    for b, m in list(can_dang(doc_lich(), so, now)):
        khoa = f"{b['id']}/{m}"
        gan_day = sum(1 for k, v in so.items() if k.endswith("/" + m)
                      and now - dt.datetime.fromisoformat(v["luc"]) < dt.timedelta(days=1))
        if gan_day >= TOI_DA_NGAY:
            print(f"{khoa}: đã đủ {TOI_DA_NGAY} bài trong 24 giờ, bỏ qua")
            continue
        try:  # lỗi mã truy cập xảy ra trước khi gửi nên lần sau được thử lại
            if m not in ket_noi:
                ket_noi[m] = MANG[m]()
        except Loi as e:
            print(f"{khoa}: CHƯA ĐĂNG, {e}")
            hong += 1
            continue
        so[khoa] = {"trang_thai": "dang-gui", "luc": now.isoformat(timespec="seconds")}
        luu_so(so, f"Bắt đầu đăng {khoa}")
        try:
            so[khoa].update(ket_noi[m].dang(b["mang"][m], b["_video"][m]))
        except (Loi, KeyError, ValueError) as e:
            so[khoa].update(trang_thai="loi", loi=str(e) if isinstance(e, Loi) else type(e).__name__)
        luu_so(so, f"Kết quả {khoa}")
        print(khoa, json.dumps(so[khoa], ensure_ascii=False))
        hong += so[khoa]["trang_thai"] != "da-dang" or "canh_bao" in so[khoa]
    return hong


def canh(den="21:20"):
    """Canh tới giờ `den` (giờ Việt Nam) và đăng đúng giờ hẹn, vì lịch cron của GitHub hay bị bỏ lượt."""
    h, p = map(int, den.split(":"))
    het = dt.datetime.now(VN).replace(hour=h, minute=p, second=0, microsecond=0)
    hong = 0
    while True:
        if os.environ.get("GITHUB_ACTIONS"):  # lấy lịch và video mới sửa trong lúc canh
            subprocess.run(["git", "pull", "-q", "--rebase"], cwd=GOC, check=True)
        hong = max(hong, chay_dang())
        now, so = dt.datetime.now(VN), doc_so()
        cho = [b["_gio"] for b in doc_lich() for m in b["mang"]
               if f"{b['id']}/{m}" not in so and now - TRE_TOI_DA <= b["_gio"] <= het]
        if now >= het or not cho:
            return hong
        nghi = min(max((min(cho) - now).total_seconds() + 1, 60), 600)
        print(f"{now:%H:%M} bài kế {min(cho).astimezone(VN):%H:%M}, chờ {nghi:.0f} giây", flush=True)
        time.sleep(nghi)


def main(lenh):
    if lenh == "thu":
        so = doc_so()
        for b in doc_lich():
            for m, n in b["mang"].items():
                print(f"[{b['gio']}] {b['id']}/{m} {so.get(b['id'] + '/' + m, {}).get('trang_thai', 'chờ')} | {n.get('video', b['video'])}")
                print("   " + "\n   ".join(f"{k}: {v}" for k, v in n.items()).replace("\n", "\n   "))
        return 0
    if lenh == "kiem-tra":
        doc_lich()
        hong = 0
        for m, lop in MANG.items():
            # Mạng chưa cài mã nào là bình thường khi kiểm tra. Lệnh "dang" thì vẫn báo lỗi.
            if not any(os.environ.get(k, "").strip() for k in lop.MA):
                print(f"{m}: CHƯA CÀI, còn thiếu {', '.join(lop.MA)}")
                continue
            try:
                print(f"{m}: OK, đúng kênh {lop().ten}")
            except Loi as e:
                hong += 1
                print(f"{m}: {e}")
        return hong
    if lenh == "dang":
        return chay_dang()
    if lenh == "canh":
        return canh()
    raise Loi("lệnh phải là thu, kiem-tra, dang hoặc canh")


if __name__ == "__main__":
    try:
        sys.exit(1 if main(sys.argv[1] if len(sys.argv) > 1 else "thu") else 0)
    except Loi as e:
        sys.exit(f"LỖI: {e}")
