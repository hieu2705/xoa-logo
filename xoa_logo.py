"""Xoá logo ở vị trí cố định cho cả thư mục ảnh.
Cài: pip install opencv-python numpy
Chạy: python xoa_logo.py thu_muc_anh [anh_nen_den.png]
Có ảnh nền đen (tạo từ Flow, cùng kích thước) thì logo được trừ ngược, sạch hơn nhiều.
Kéo khung quanh logo trên ảnh đầu tiên rồi nhấn Enter. Kết quả nằm trong thu_muc_anh/da_xoa.
"""
import sys
from pathlib import Path
import cv2
import numpy as np

def doc(p):  # đọc được đường dẫn có dấu trên Windows
    return cv2.imdecode(np.fromfile(str(p), np.uint8), cv2.IMREAD_COLOR)

def xoa(img, box):
    """box = (x, y, w, h) tính theo tỉ lệ 0..1. Mask hình ngôi sao 4 cánh."""
    H, W = img.shape[:2]
    x, y, w, h = box[0]*W, box[1]*H, box[2]*W, box[3]*H
    yy, xx = np.mgrid[0:H, 0:W]
    d = (np.abs((xx - x - w/2)/(w/2))**0.7 + np.abs((yy - y - h/2)/(h/2))**0.7)
    mask = (d <= 1.05).astype(np.uint8)*255
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
    return cv2.inpaint(img, mask, 3, cv2.INPAINT_TELEA)

def lay_alpha(cal):
    """Ảnh nền đen có logo trắng -> độ trong suốt của logo ở từng điểm (góc dưới phải)."""
    g = cal.astype(np.float32).mean(axis=2)
    H, W = g.shape
    y0, x0 = int(H*0.75), int(W*0.75)
    goc = g[y0:, x0:]
    nen = np.median(goc)
    a = np.zeros_like(g)
    a[y0:, x0:] = np.clip((goc - nen)/(255 - nen), 0, 0.99)
    a[a < 0.02] = 0
    if not a.any():
        sys.exit("Không thấy logo trong ảnh nền đen.")
    return a[..., None]

def tru_logo(img, a):
    r = (img.astype(np.float32) - a*255)/(1 - a)
    return np.clip(r + 0.5, 0, 255).astype(np.uint8)

def chon_bang_cua_so():
    from tkinter import Tk, filedialog
    root = Tk(); root.withdraw()
    d = filedialog.askdirectory(title="Chọn thư mục ảnh")
    if not d:
        sys.exit("Chưa chọn thư mục.")
    sys.argv.append(d)
    f = filedialog.askopenfilename(title="Chọn ảnh nền đen den.png (bấm Cancel nếu không có)")
    if f:
        sys.argv.append(f)
    root.destroy()

def uoc_luong_alpha(files, box):
    """Đo độ trong suốt của logo từ nhiều ảnh cùng cỡ. Trả về None nếu không đủ dữ liệu."""
    size, mau = None, []
    for p in files[:60]:
        img = doc(p)
        if img is None or (size and img.shape[:2] != size):
            continue
        size = img.shape[:2]
        H, W = size
        x, y, w, h = int(box[0]*W), int(box[1]*H), int(box[2]*W)+1, int(box[3]*H)+1
        x0, y0 = max(0, x - w//2), max(0, y - h//2)
        x1, y1 = min(W, x + w + w//2), min(H, y + h + h//2)
        cat = img[y0:y1, x0:x1]
        mask = np.zeros(cat.shape[:2], np.uint8)
        mask[max(0, y-y0-3):y-y0+h+3, max(0, x-x0-3):x-x0+w+3] = 255
        nen = cv2.inpaint(cat, mask, 5, cv2.INPAINT_NS).astype(np.float32)
        t = (cat.astype(np.float32) - nen).sum(axis=2) / np.maximum((255 - nen).sum(axis=2), 60)
        t[mask == 0] = 0
        mau.append(t)
        vung = (y0, y1, x0, x1)
    if len(mau) < 6:
        return None
    a = np.median(np.stack(mau), axis=0).astype(np.float32)
    dinh = np.percentile(a, 97)
    if dinh < 0.1:
        return None
    loi = (a > dinh*0.5).astype(np.uint8)
    n, nhan, tk, _ = cv2.connectedComponentsWithStats(loi)
    if n < 2:
        return None
    loi = (nhan == 1 + np.argmax(tk[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    trong = cv2.erode(loi, np.ones((5, 5), np.uint8)) > 0
    if trong.any():
        muc = float(np.median(a[trong]))
        a[trong] = muc                      # phần giữa logo đậm đều
        a = np.minimum(a, muc)
    a[cv2.dilate(loi, np.ones((5, 5), np.uint8)) == 0] = 0
    full = np.zeros(size, np.float32)
    y0, y1, x0, x1 = vung
    full[y0:y1, x0:x1] = np.clip(a, 0, 0.95)
    return full[..., None]

def tim_logo(files):
    """Logo nằm yên một chỗ còn cảnh thì thay đổi: tìm đốm sáng lặp lại ở góc dưới phải.
    Trả về box theo tỉ lệ 0..1, hoặc None nếu không chắc."""
    size, mau = None, []
    for p in files[:60]:
        img = doc(p)
        if img is None or (size and img.shape[:2] != size):
            continue
        size = img.shape[:2]
        H, W = size
        g = cv2.cvtColor(img[H//2:, W//2:], cv2.COLOR_BGR2GRAY)
        k = max(15, min(H, W)//8) | 1
        mau.append(g.astype(np.float32) - cv2.medianBlur(g, k))
    if len(mau) < 6:
        return None
    m = np.median(np.stack(mau), axis=0).astype(np.float32)
    m = cv2.GaussianBlur(m, (3, 3), 0)
    H, W = size
    dinh = float(np.percentile(m, 99.9))
    if dinh < 12:
        return None
    n, _, tk, _ = cv2.connectedComponentsWithStats((m > dinh*0.35).astype(np.uint8))
    tot = None
    for x, y, w, h, dt in tk[1:n]:
        vuong = 0.7 < w/h < 1.4
        co = 0.02 < max(w, h)/min(H, W) < 0.15
        if vuong and co and dt > 0.15*w*h and (tot is None or dt > tot[4]):
            tot = (x, y, w, h, dt)
    if tot is None:
        return None
    x, y, w, h, _ = tot
    le = max(2, w//12)
    return ((W//2 + x - le)/W, (H//2 + y - le)/H, (w + 2*le)/W, (h + 2*le)/H)

def main():
    if len(sys.argv) < 2:
        chon_bang_cua_so()
    src = Path(sys.argv[1])
    files = sorted(p for p in src.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"})
    if not files:
        sys.exit("Không có ảnh trong thư mục.")
    a = box = None
    if len(sys.argv) > 2:
        a = lay_alpha(doc(sys.argv[2]))
    else:
        first = doc(files[0])
        s = min(1.0, 900/max(first.shape[:2]))
        view = cv2.resize(first, None, fx=s, fy=s)
        x, y, w, h = cv2.selectROI("Keo khung sat logo, Enter", view)
        cv2.destroyAllWindows()
        if not w or not h:
            sys.exit("Chưa chọn vùng logo.")
        vh, vw = view.shape[:2]
        box = (x/vw, y/vh, w/vw, h/vh)
    if a is None:
        a = uoc_luong_alpha(files, box)
    out = src/"da_xoa"
    out.mkdir(exist_ok=True)
    loi = []
    for p in files:
        img = doc(p)
        if img is None or (a is not None and img.shape[:2] != a.shape[:2]):
            loi.append(p.name); continue
        r = tru_logo(img, a) if a is not None else xoa(img, box)
        opts = [cv2.IMWRITE_JPEG_QUALITY, 98] if p.suffix.lower() in {".jpg", ".jpeg"} else []
        ok, buf = cv2.imencode(p.suffix.lower(), r, opts)
        if ok:
            buf.tofile(str(out/p.name))  # giữ nguyên tên và đuôi file
        else:
            loi.append(p.name)
    print(f"Xong {len(files)-len(loi)}/{len(files)} ảnh.")
    if loi:
        print("Chưa xử lý (lỗi đọc hoặc khác kích thước):", ", ".join(loi))

if __name__ == "__main__":
    main()
