#!/usr/bin/env python3
"""Gambar sampul artikel (1200x630) dari foto asli seragam + judul artikel.

Dipanggil oleh tools/build.py. Hasil: assets/img/blog/<slug>.jpg
Dipakai sebagai gambar utama artikel, og:image, thumbnail di daftar blog, dan gambar di schema.
Butuh: pip install pillow
"""
import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
FOTO = ROOT / "assets/img/foto"
OUT = ROOT / "assets/img/blog"
FONT_JUDUL = str(ROOT / "tools/fonts/Fredoka-Bold.ttf")
FONT_TEKS = str(ROOT / "tools/fonts/Figtree-Bold.ttf")

LANGIT = (207, 230, 255)
BIRU = (27, 63, 143)
KUNING = (255, 203, 46)
MERAH = (240, 83, 63)
PUTIH = (255, 255, 255)
W, H, PANEL = 1200, 630, 660


def katalog():
    return json.loads((FOTO / "katalog.json").read_text(encoding="utf-8"))


def pilih_foto(slug, nama=None, kecuali=()):
    """Foto dari frontmatter `foto`, atau dipilih tetap berdasarkan slug."""
    kat = katalog()
    if nama:
        if nama not in kat:
            raise SystemExit(f"{slug}: foto '{nama}' tidak ada di assets/img/foto/katalog.json")
        return nama
    pilihan = [k for k in sorted(kat) if k not in kecuali] or sorted(kat)
    return pilihan[int(hashlib.md5(slug.encode()).hexdigest(), 16) % len(pilihan)]


def _bungkus(draw, teks, font, lebar):
    baris, kini = [], ""
    for kata in teks.split():
        coba = f"{kini} {kata}".strip()
        if draw.textlength(coba, font=font) <= lebar:
            kini = coba
        else:
            baris.append(kini)
            kini = kata
    if kini:
        baris.append(kini)
    return baris


def buat(slug, judul, foto):
    OUT.mkdir(parents=True, exist_ok=True)
    tujuan = OUT / f"{slug}.jpg"

    S = 2  # gambar di 2x lalu diperkecil supaya tepi lengkung halus
    img = Image.new("RGB", (W * S, H * S), LANGIT)
    d = ImageDraw.Draw(img)
    # matahari kuning di pojok kanan atas
    d.ellipse((W * S - 190 * S, -110 * S, W * S + 90 * S, 170 * S), fill=KUNING)

    # foto dalam bingkai jendela (atas melengkung), bingkai putih
    fx, fy, fw, fh, tepi = 712, 56, 420, 574, 12
    foto_img = ImageOps.fit(Image.open(FOTO / foto).convert("RGB"), ((fw - 2 * tepi) * S, (fh - tepi) * S), centering=(0.5, 0.3))
    def jendela(w, h, r_bawah):
        m = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(m)
        md.rounded_rectangle((0, w // 2, w - 1, h - 1 + r_bawah), radius=r_bawah, fill=255)
        md.ellipse((0, 0, w - 1, w - 1), fill=255)
        md.rectangle((0, w // 2, w - 1, h - 1 - r_bawah), fill=255)
        return m
    luar = jendela(fw * S, (fh + 40) * S, 40 * S).crop((0, 0, fw * S, fh * S))
    img.paste(PUTIH, (fx * S, fy * S), luar)
    dalam = jendela((fw - 2 * tepi) * S, (fh - tepi + 40) * S, 30 * S).crop((0, 0, (fw - 2 * tepi) * S, (fh - tepi) * S))
    img.paste(foto_img, ((fx + tepi) * S, (fy + tepi) * S), dalam)

    # label kecil
    ft_label = ImageFont.truetype(FONT_TEKS, 26 * S)
    teks_label = "Blog Konveksi Hasan"
    lw = d.textlength(teks_label, font=ft_label)
    d.rounded_rectangle((60 * S, 54 * S, 60 * S + lw + 36 * S, 100 * S), radius=14 * S, fill=PUTIH)
    d.text((78 * S, 61 * S), teks_label, font=ft_label, fill=BIRU)

    for ukuran in (66, 60, 54, 48, 44):
        f = ImageFont.truetype(FONT_JUDUL, ukuran * S)
        baris = _bungkus(d, judul, f, (PANEL - 110) * S)
        if len(baris) <= 5:
            break
    y = 132 * S
    tinggi = int(ukuran * 1.12 * S)
    for b in baris[:5]:
        d.text((58 * S, y), b, font=f, fill=BIRU)
        y += tinggi
    d.rounded_rectangle((60 * S, (H - 92) * S, 60 * S + 64 * S, (H - 84) * S), radius=4 * S, fill=MERAH)
    d.text((60 * S, (H - 72) * S), "konveksihasan.com", font=ImageFont.truetype(FONT_TEKS, 26 * S), fill=BIRU)
    img = img.resize((W, H), Image.LANCZOS)

    img.save(tujuan, "JPEG", quality=84, optimize=True, progressive=True)
    return tujuan
