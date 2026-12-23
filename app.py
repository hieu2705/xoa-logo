"""App xoá logo hàng loạt. Cần: opencv-python numpy pillow"""
import os, re, threading, queue
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import cv2
from PIL import Image, ImageTk
from xoa_logo import doc, xoa, lay_alpha, tru_logo, uoc_luong_alpha, tim_logo

BG, PANEL, CHU, MO, NHAN = "#1d2430", "#283142", "#f2f4f8", "#9aa6ba", "#f2b84b"
DUOI = {".png", ".jpg", ".jpeg", ".webp"}

def so_tu_nhien(p):  # 1, 2, ... 10 chứ không phải 1, 10, 2
    return [(0, int(t)) if t.isdigit() else (1, t.lower()) for t in re.split(r"(\d+)", p.name) if t]

class App:
    def __init__(self, root):
        self.root, self.files, self.i = root, [], 0
        self.alpha = self.box = self.keo = self.tu_do = None
        self.q, self.dang_chay = queue.Queue(), False
        root.title("Xoá logo hàng loạt"); root.geometry("1100x720"); root.minsize(900, 600)
        root.configure(bg=BG)

        trai = tk.Frame(root, bg=PANEL, width=270, padx=18, pady=18)
        trai.pack(side="left", fill="y"); trai.pack_propagate(False)
        def chu(t, mau=CHU, co=10, **kw):
            l = tk.Label(trai, text=t, bg=PANEL, fg=mau, font=("Segoe UI", co), wraplength=230, justify="left", anchor="w", **kw)
            l.pack(fill="x", pady=(0, 6)); return l
        def nut(t, lenh, chinh=False):
            b = tk.Button(trai, text=t, command=lenh, relief="flat", cursor="hand2", pady=8,
                          font=("Segoe UI", 11, "bold" if chinh else "normal"),
                          bg=NHAN if chinh else "#39445a", fg=BG if chinh else CHU)
            b.pack(fill="x", pady=(0, 8)); return b

        chu("Xoá logo hàng loạt", co=16)
        self.n1 = nut("Chọn thư mục ảnh", self.chon_thu_muc)
        self.tt_thu_muc = chu("Chưa chọn thư mục", MO)
        self.n2 = nut("Chọn ảnh nền đen (nên có)", self.chon_den)
        self.tt_den = chu("Không bắt buộc: app tự tìm logo", MO)
        self.xem = tk.BooleanVar()
        tk.Checkbutton(trai, text="Xem thử kết quả", variable=self.xem, command=self.ve, bg=PANEL, fg=CHU,
                       selectcolor=BG, activebackground=PANEL, activeforeground=CHU,
                       font=("Segoe UI", 11)).pack(anchor="w", pady=10)
        self.n3 = nut("Xoá logo tất cả ảnh", self.chay, True)
        self.thanh = ttk.Progressbar(trai); self.thanh.pack(fill="x", pady=6)
        self.tt = chu("", MO)
        nut("Mở thư mục kết quả", self.mo_ket_qua)

        phai = tk.Frame(root, bg=BG, padx=14, pady=14); phai.pack(side="left", fill="both", expand=True)
        duoi = tk.Frame(phai, bg=BG); duoi.pack(side="bottom", fill="x", pady=(8, 0))
        for t, d, ben in (("Ảnh trước", -1, "left"), ("Ảnh sau", 1, "right")):
            tk.Button(duoi, text=t, command=lambda d=d: self.doi(d), bg="#39445a", fg=CHU, relief="flat", padx=16, pady=5).pack(side=ben)
        self.ten = tk.Label(duoi, bg=BG, fg=CHU, font=("Segoe UI", 11)); self.ten.pack()
        self.cv = tk.Canvas(phai, bg="#131822", highlightthickness=0, cursor="crosshair")
        self.cv.pack(fill="both", expand=True)
        self.cv.bind("<Configure>", lambda e: self.ve())
        self.cv.bind("<ButtonPress-1>", self.bat_dau)
        self.cv.bind("<B1-Motion>", self.dang_keo)
        self.cv.bind("<ButtonRelease-1>", self.tha)

    def chon_thu_muc(self):
        d = filedialog.askdirectory(title="Chọn thư mục ảnh")
        if d: self.nap(d)

    def nap(self, d):
        self.thu_muc = Path(d)
        self.files = sorted((p for p in self.thu_muc.iterdir() if p.suffix.lower() in DUOI), key=so_tu_nhien)
        self.i = 0
        self.box = self.tu_do = None
        self.tt_thu_muc.config(text=f"{len(self.files)} ảnh trong {self.thu_muc}")
        self.ve()
        if self.alpha is None:
            self.tt.config(text="Đang tự tìm logo..."); self.root.update_idletasks()
            self.box = tim_logo(self.files)
            if self.box:
                self.do_logo()
            else:
                self.tt.config(text="Không tự tìm được: hãy kéo khung quanh logo")
            self.ve()

    def do_logo(self):
        self.tt.config(text="Đang đo logo từ các ảnh..."); self.root.update_idletasks()
        self.tu_do = uoc_luong_alpha(self.files, self.box)
        self.tt.config(text="Đã thấy logo (khung vàng). Sai thì kéo lại." if self.tu_do is not None
                       else "Không đo được: kéo lại khung, hoặc sẽ tô đè")

    def chon_den(self):
        f = filedialog.askopenfilename(title="Chọn ảnh nền đen", filetypes=[("Ảnh", "*.png *.jpg *.jpeg *.webp")])
        if not f: return
        img = doc(f)
        try:
            if img is None: raise SystemExit("Không đọc được ảnh.")
            self.alpha = lay_alpha(img)
        except SystemExit as e:
            return messagebox.showerror("Ảnh nền đen", str(e))
        self.tt_den.config(text="Đã đọc logo từ " + Path(f).name)
        self.ve()

    def xu_ly(self, img):
        if self.alpha is not None:
            return tru_logo(img, self.alpha) if img.shape[:2] == self.alpha.shape[:2] else None
        if not self.box: return None
        if self.tu_do is not None and img.shape[:2] == self.tu_do.shape[:2]:
            return tru_logo(img, self.tu_do)
        return xoa(img, self.box)

    def doi(self, d):
        if self.files:
            self.i = (self.i + d) % len(self.files); self.ve()

    def ve(self):
        self.cv.delete("all")
        W, H = self.cv.winfo_width(), self.cv.winfo_height()
        if not self.files:
            self.cv.create_text(W/2, H/2, text="Bấm “Chọn thư mục ảnh” để bắt đầu", fill=MO, font=("Segoe UI", 13))
            return
        p = self.files[self.i]; img = doc(p)
        self.ten.config(text=f"{p.name}   ({self.i+1}/{len(self.files)})")
        if img is None: return
        if self.xem.get():
            r = self.xu_ly(img)
            if r is not None: img = r
        h, w = img.shape[:2]; s = min(W/w, H/h)
        nw, nh = max(1, int(w*s)), max(1, int(h*s))
        self.khung = ((W-nw)//2, (H-nh)//2, nw, nh)
        self.anh = ImageTk.PhotoImage(Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB)).resize((nw, nh)))
        self.cv.create_image(self.khung[0], self.khung[1], image=self.anh, anchor="nw")
        if self.box and self.alpha is None and not self.xem.get():
            x0, y0, nw, nh = self.khung; x, y, bw, bh = self.box
            self.cv.create_rectangle(x0+x*nw, y0+y*nh, x0+(x+bw)*nw, y0+(y+bh)*nh, outline=NHAN, width=2)

    def trong_anh(self, e):
        x0, y0, nw, nh = self.khung
        return min(max(e.x, x0), x0+nw), min(max(e.y, y0), y0+nh)

    def bat_dau(self, e):
        if self.files and self.alpha is None and not self.dang_chay:
            self.keo = self.trong_anh(e)

    def dang_keo(self, e):
        if self.keo:
            self.cv.delete("keo")
            self.cv.create_rectangle(*self.keo, *self.trong_anh(e), outline=NHAN, width=2, tags="keo")

    def tha(self, e):
        if not self.keo: return
        (ax, ay), (bx, by) = self.keo, self.trong_anh(e); self.keo = None
        x0, y0, nw, nh = self.khung
        if abs(bx-ax) > 4 and abs(by-ay) > 4:
            self.box = ((min(ax, bx)-x0)/nw, (min(ay, by)-y0)/nh, abs(bx-ax)/nw, abs(by-ay)/nh)
            self.do_logo()
        self.ve()

    def chay(self):
        if not self.files: return messagebox.showinfo("Chưa có ảnh", "Hãy chọn thư mục ảnh.")
        if self.alpha is None and not self.box:
            return messagebox.showinfo("Chưa biết logo ở đâu", "Chọn ảnh nền đen hoặc kéo khung quanh logo.")
        self.dang_chay = True
        for n in (self.n1, self.n2, self.n3): n.config(state="disabled")
        self.thanh.config(maximum=len(self.files), value=0)
        threading.Thread(target=self.lam, args=(list(self.files), self.thu_muc/"da_xoa"), daemon=True).start()
        self.theo_doi()

    def lam(self, files, out):
        loi = []
        for k, p in enumerate(files, 1):
            try:
                out.mkdir(exist_ok=True)
                img = doc(p)
                r = None if img is None else self.xu_ly(img)
                opts = [cv2.IMWRITE_JPEG_QUALITY, 98] if p.suffix.lower() in {".jpg", ".jpeg"} else []
                ok, buf = cv2.imencode(p.suffix.lower(), r, opts)
                buf.tofile(str(out/p.name))
            except Exception:
                loi.append(p.name)
            self.q.put((k, None))
        self.q.put((len(files), loi))

    def theo_doi(self):
        while not self.q.empty():
            k, loi = self.q.get()
            self.thanh["value"] = k; self.tt.config(text=f"Đang xử lý {k}/{len(self.files)}")
            if loi is not None:
                self.dang_chay = False
                for n in (self.n1, self.n2, self.n3): n.config(state="normal")
                self.tt.config(text=f"Xong {k-len(loi)}/{k} ảnh")
                if loi: messagebox.showwarning("Ảnh chưa xử lý", "Lỗi đọc/ghi hoặc khác kích thước:\n" + ", ".join(loi))
                return
        self.root.after(100, self.theo_doi)

    def mo_ket_qua(self):
        out = getattr(self, "thu_muc", Path("."))/"da_xoa"
        if out.is_dir() and hasattr(os, "startfile"): os.startfile(out)
        else: messagebox.showinfo("Kết quả", "Chưa có thư mục da_xoa.")

if __name__ == "__main__":
    root = tk.Tk(); App(root); root.mainloop()
