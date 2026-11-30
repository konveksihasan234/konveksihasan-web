#!/usr/bin/env python3
"""Build situs statis konveksihasan.com.

Sumber:
  templates/home.html      isi beranda
  content/posts/*.md       artikel blog (frontmatter + markdown)
Hasil (di root repo, ikut di-commit dan di-deploy cPanel):
  index.html, blog/index.html, blog/<slug>/index.html, 404.html, sitemap.xml, robots.txt

Pakai:  python3 tools/build.py
Butuh:  pip install markdown
"""
import hashlib
import html
import json
import os
import re
from datetime import date, datetime
from pathlib import Path
from urllib.parse import quote
from zoneinfo import ZoneInfo

import markdown
from PIL import Image

import cover

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://konveksihasan.com"
NAMA = "Konveksi Hasan"
WA_NOMOR = "6281287658415"
WA_TAMPIL = "0812-8765-8415"
MAPS_URL = "https://maps.google.com/?cid=2999370790668443718"
WA_PESAN = "Halo Konveksi Hasan, saya ingin tanya pesanan seragam TK."
WA_LINK = f"https://wa.me/{WA_NOMOR}?text={quote(WA_PESAN)}"

WA_ICON = (
    '<svg class="ikon-wa" viewBox="0 0 24 24" aria-hidden="true" fill="currentColor">'
    '<path d="M12.04 2C6.58 2 2.13 6.45 2.13 11.91c0 1.75.46 3.45 1.32 4.95L2.05 22l5.25-1.38'
    'c1.45.79 3.08 1.21 4.74 1.21 5.46 0 9.91-4.45 9.91-9.91S17.5 2 12.04 2zm5.8 14.06c-.24.68'
    '-1.42 1.31-1.96 1.36-.5.05-1.13.07-1.83-.11-.42-.13-.96-.31-1.65-.61-2.9-1.25-4.79-4.17'
    '-4.94-4.36-.14-.19-1.18-1.57-1.18-3s.75-2.13 1.02-2.42c.26-.29.58-.36.77-.36h.55c.18 0 '
    '.42-.07.65.5.24.58.82 2.01.89 2.15.07.15.12.32.02.51-.1.19-.14.31-.29.48-.14.17-.3.37'
    '-.43.5-.14.14-.29.3-.13.59.17.29.74 1.22 1.59 1.98 1.09.97 2.01 1.27 2.3 1.42.29.14.46'
    '.12.62-.07.17-.19.72-.84.91-1.13.19-.29.38-.24.65-.14.26.1 1.68.79 1.97.94.29.14.48.22'
    '.55.34.07.12.07.7-.17 1.38z"/></svg>'
)

LOGO = (
    '<svg width="40" height="40" viewBox="0 0 40 40" aria-hidden="true">'
    '<circle cx="20" cy="20" r="19" fill="#1F3A68"/>'
    '<path d="M11 14 L16 11 Q20 14 24 11 L29 14 L33 19 L30 22 L27 20 L27 30 L13 30 L13 20 '
    'L10 22 L7 19 Z" fill="#fff"/>'
    '<path d="M16 11 Q20 14 24 11 L23 16 L20 14 L17 16 Z" fill="#FFC845"/>'
    '<path d="M15 27 h10" stroke="#E2403A" stroke-width="1.6" stroke-dasharray="2 2"/>'
    '</svg>'
)

CSS_VER = hashlib.md5((ROOT / "assets/css/style.css").read_bytes()).hexdigest()[:8]

BULAN = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli",
         "Agustus", "September", "Oktober", "November", "Desember"]


def tanggal_id(d: date) -> str:
    return f"{d.day} {BULAN[d.month - 1]} {d.year}"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


# ---------- layout ----------

OG_DEFAULT = SITE + "/assets/img/og-default.jpg"


def layout(*, title, description, path, body, aktif="", jsonld=None, og_type="website",
           og_image=None, og_alt="Konveksi seragam TK Konveksi Hasan", extra_head="", noindex=False):
    url = SITE + path
    og_image = og_image or OG_DEFAULT
    robots = "noindex, follow" if noindex else "index, follow, max-image-preview:large, max-snippet:-1"
    nav = [("/", "Beranda", "beranda"), ("/#produk", "Produk", "produk"),
           ("/#cara-pesan", "Cara pesan", "cara"), ("/blog/", "Blog", "blog")]
    nav_html = "".join(
        f'<a href="{href}"{" aria-current=\"page\"" if key == aktif else ""}>{label}</a>'
        for href, label, key in nav
    )
    ld = ""
    for obj in (jsonld or []):
        ld += f'<script type="application/ld+json">{json.dumps(obj, ensure_ascii=False)}</script>\n'
    tahun = date.today().year
    return f"""<!doctype html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{url}">
<meta property="og:locale" content="id_ID">
<meta property="og:site_name" content="{NAMA}">
<meta property="og:image" content="{og_image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_alt)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{og_image}">
{extra_head}
<meta name="theme-color" content="#1F3A68">
<link rel="icon" href="/assets/img/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="/assets/img/apple-touch-icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Baloo+2:wght@600;700;800&family=Figtree:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/css/style.css?v={CSS_VER}">
{ld}</head>
<body>
<header class="kepala">
  <div class="wadah">
    <a class="merek" href="/">{LOGO}<span class="merek-nama">Konveksi Hasan<small>Seragam TK dan PAUD</small></span></a>
    <nav class="nav" aria-label="Menu utama">{nav_html}
      <a class="tombol tombol-wa tombol-kecil" href="{WA_LINK}" target="_blank" rel="noopener">{WA_ICON} WhatsApp</a>
    </nav>
  </div>
</header>
<main>
{body}
</main>
<footer class="kaki">
  <div class="wadah">
    <div class="kaki-grid">
      <div>
        <h3>Konveksi Hasan</h3>
        <p>Konveksi seragam TK dan PAUD: nasional, muslim, olahraga, dan kotak-kotak. Minimal order 25 pcs.</p>
      </div>
      <div>
        <h3>Kontak</h3>
        <ul>
          <li>WhatsApp: <a href="{WA_LINK}" target="_blank" rel="noopener">{WA_TAMPIL}</a></li>
          <li>Alamat: <a href="{MAPS_URL}" target="_blank" rel="noopener">Bawan RT.02/RW.10, Dusun IV, Mrisen, Kec. Juwiring, Kab. Klaten, Jawa Tengah 57472</a></li>
          <li>Jam buka: setiap hari, 09.00 sampai 19.00 WIB</li>
        </ul>
      </div>
      <div>
        <h3>Menu</h3>
        <ul>
          <li><a href="/#produk">Produk</a></li>
          <li><a href="/#cara-pesan">Cara pesan</a></li>
          <li><a href="/blog/">Blog</a></li>
          <li><a href="/#faq">Pertanyaan umum</a></li>
        </ul>
      </div>
    </div>
    <p class="kaki-bawah">© {tahun} Konveksi Hasan. konveksihasan.com</p>
  </div>
</footer>
<a class="wa-mengambang" href="{WA_LINK}" target="_blank" rel="noopener" aria-label="Chat WhatsApp Konveksi Hasan">{WA_ICON}</a>
</body>
</html>
"""


# ---------- FAQ beranda ----------

FAQ = [
    ("Berapa minimal order seragam TK?",
     "Minimal order 25 pcs. Jumlah ini biasanya setara satu sampai dua kelas TK."),
    ("Berapa harga seragam TK per set?",
     "Kisarannya Rp70.000 sampai Rp100.000 per set (atasan dan bawahan). Harga pastinya tergantung jumlah, ukuran, item yang dipesan, dan detail lainnya, jadi silakan tanya lewat WhatsApp."),
    ("Berapa lama seragam selesai dibuat?",
     "Produksi memakan waktu 3 minggu sampai 1 bulan, tergantung antrean order saat itu. Pesan lebih awal sebelum tahun ajaran baru supaya tidak terburu-buru."),
    ("Model seragam TK apa yang tersedia?",
     "Seragam nasional TK (kemeja putih, rompi biru dengan badge TK, dasi atau dasi kupu-kupu, rok lipit atau celana pendek, topi putih-biru), seragam muslim, seragam PAUD, seragam olahraga, dan model kotak-kotak. Warna dan model bisa disesuaikan dengan seragam sekolah."),
    ("Ukuran apa saja yang tersedia?",
     "Tersedia beberapa pilihan ukuran. Kirim jumlah siswa per ukuran lewat WhatsApp, nanti kami bantu cocokkan."),
    ("Bagaimana cara memesan?",
     f"Hubungi WhatsApp {WA_TAMPIL}, sebutkan nama sekolah, jumlah siswa, dan target tanggal. Kami balas dengan penawaran dan estimasi selesai."),
]


def faq_html():
    return "".join(f"<details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in FAQ)


def faq_jsonld():
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q,
                            "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in FAQ]}


# ---------- artikel ----------

FM = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.S)


def baca_post(p: Path):
    teks = p.read_text(encoding="utf-8")
    m = FM.match(teks)
    if not m:
        raise SystemExit(f"Frontmatter tidak ditemukan: {p}")
    meta = {}
    for baris in m.group(1).splitlines():
        if ":" in baris:
            k, v = baris.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    for wajib in ("title", "description", "date"):
        if wajib not in meta:
            raise SystemExit(f"{p.name}: field '{wajib}' wajib ada")
    meta["date"] = datetime.strptime(meta["date"], "%Y-%m-%d").date()
    meta["slug"] = meta.get("slug") or p.stem
    meta["isi_html"] = markdown.markdown(m.group(2), extensions=["tables", "sane_lists"])
    meta["status"] = meta.get("status", "publish")
    # foto asli untuk sampul dan untuk di dalam artikel (lihat assets/img/foto/katalog.json)
    meta["foto"] = cover.pilih_foto(meta["slug"], meta.get("foto"))
    meta["foto_isi"] = cover.pilih_foto(meta["slug"] + "-isi", meta.get("foto_isi"), kecuali=(meta["foto"],))
    meta["sampul"] = f"/assets/img/blog/{meta['slug']}.jpg"
    # judul untuk <title>: pakai seo_title bila ada, tambah nama merek bila masih <= 60 karakter
    dasar = meta.get("seo_title") or meta["title"]
    dengan_merek = f"{dasar} | {NAMA}"
    meta["page_title"] = dengan_merek if len(dengan_merek) <= 60 else dasar
    return meta


def kartu_post(post, h="h3"):
    return (
        f'<li class="artikel-item"><a href="/blog/{post["slug"]}/">'
        f'<img class="artikel-thumb" src="{post["sampul"]}" alt="{esc(cover.katalog()[post["foto"]])}" width="1200" height="630" loading="lazy">'
        f'<time datetime="{post["date"].isoformat()}">{tanggal_id(post["date"])}</time>'
        f'<{h}>{esc(post["title"])}</{h}><p>{esc(post["description"])}</p></a></li>'
    )


def daftar_post(posts, h="h3"):
    if not posts:
        return '<p class="artikel-kosong">Artikel pertama segera terbit.</p>'
    return '<ul class="daftar-artikel">' + "".join(kartu_post(p, h) for p in posts) + "</ul>"


def figur_foto(nama):
    """<figure> berisi foto asli dari assets/img/foto beserta keterangan dari katalog."""
    ket = cover.katalog()[nama]
    with Image.open(ROOT / "assets/img/foto" / nama) as im:
        w, h = im.size
    return (f'<figure class="artikel-foto"><img src="/assets/img/foto/{nama}" alt="{esc(ket)}" '
            f'width="{w}" height="{h}" loading="lazy"><figcaption>{esc(ket)}. Foto: Konveksi Hasan.</figcaption></figure>')


def sisipkan_foto(isi_html, figur):
    """Taruh foto sebelum subjudul (h2) kedua; bila tidak ada, di akhir isi."""
    posisi = [m.start() for m in re.finditer(r"<h2[\s>]", isi_html)]
    if len(posisi) >= 2:
        return isi_html[:posisi[1]] + figur + "\n" + isi_html[posisi[1]:]
    return isi_html + figur


def halaman_post(post, semua_post):
    path = f"/blog/{post['slug']}/"
    lain = [p for p in semua_post if p["slug"] != post["slug"]][:3]
    terkait = ""
    if lain:
        terkait = ('<section class="terkait"><h2>Artikel lainnya</h2><ul>' + "".join(
            f'<li><a href="/blog/{p["slug"]}/">{esc(p["title"])}</a></li>' for p in lain) + "</ul></section>")
    body = f"""<article class="artikel">
  <div class="wadah artikel-tata">
    <div class="artikel-isi">
      <nav class="remah" aria-label="Remah roti"><a href="/">Beranda</a> / <a href="/blog/">Blog</a></nav>
      <h1>{esc(post['title'])}</h1>
      <p class="artikel-meta">Diterbitkan <time datetime="{post['date'].isoformat()}">{tanggal_id(post['date'])}</time> oleh Konveksi Hasan</p>
      <figure class="artikel-sampul"><img src="{post['sampul']}" alt="{esc(post['title'])}" width="1200" height="630" fetchpriority="high"></figure>
      {sisipkan_foto(post['isi_html'], figur_foto(post['foto_isi']))}
      <div class="kotak-cta">
        <p>Pesan seragam TK untuk sekolah Anda. Minimal order 25 pcs, kisaran Rp70.000 sampai Rp100.000 per set (atasan dan bawahan).</p>
        <a class="tombol tombol-wa" href="{WA_LINK}" target="_blank" rel="noopener">{WA_ICON} Minta penawaran via WhatsApp</a>
      </div>
      <p class="artikel-balik">Lihat juga: <a href="/#produk">detail seragam nasional TK</a> dan <a href="/#cara-pesan">cara pesan</a>.</p>
      {terkait}
    </div>
    <aside class="artikel-samping" aria-label="Info pemesanan">
      <div class="kartu-pesan">
        <p class="kp-judul">Pesan seragam di Konveksi Hasan</p>
        <dl>
          <dt>Harga</dt><dd>Rp70.000 sampai Rp100.000 per set (atasan dan bawahan)</dd>
          <dt>Minimal order</dt><dd>25 pcs</dd>
          <dt>Lama produksi</dt><dd>3 minggu sampai 1 bulan</dd>
          <dt>Dijahit di</dt><dd>Juwiring, Klaten</dd>
          <dt>Jam buka</dt><dd>Setiap hari, 09.00 sampai 19.00 WIB</dd>
        </dl>
        <a class="tombol tombol-wa" href="{WA_LINK}" target="_blank" rel="noopener">{WA_ICON} Minta penawaran</a>
        <a class="kp-model" href="/#model-lain">Lihat contoh model</a>
      </div>
    </aside>
  </div>
</article>"""
    jsonld = [{
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": post["title"],
        "description": post["description"],
        "datePublished": post["date"].isoformat(),
        "dateModified": post.get("updated", post["date"].isoformat()) if isinstance(post.get("updated"), str) else post["date"].isoformat(),
        "author": {"@type": "Organization", "name": NAMA, "url": SITE},
        "publisher": {"@type": "Organization", "name": NAMA, "url": SITE},
        "mainEntityOfPage": SITE + path,
        "inLanguage": "id-ID",
        "image": [SITE + post["sampul"], SITE + "/assets/img/foto/" + post["foto_isi"]],
        "keywords": post.get("keyword", ""),
    }, {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Beranda", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE + "/blog/"},
            {"@type": "ListItem", "position": 3, "name": post["title"], "item": SITE + path},
        ],
    }]
    extra = (f'<meta property="article:published_time" content="{post["date"].isoformat()}">\n'
             f'<meta property="article:author" content="{NAMA}">')
    return path, layout(title=post["page_title"], description=post["description"],
                        path=path, body=body, aktif="blog", jsonld=jsonld, og_type="article",
                        og_alt=post["title"], extra_head=extra, og_image=SITE + post["sampul"])


# ---------- foto produk ----------

def foto_produk():
    for nama in ("produk.webp", "produk.jpg", "produk.png"):
        if (ROOT / "assets/img" / nama).exists():
            return (f'<img src="/assets/img/{nama}" alt="Seragam nasional TK buatan Konveksi Hasan" '
                    f'width="540" height="704" loading="lazy" style="border-radius:18px;width:100%;height:auto">')
    # ilustrasi sementara sampai foto produk dikirim
    return """<svg viewBox="0 0 360 300" role="img" aria-label="Ilustrasi tumpukan seragam terlipat">
  <rect x="40" y="210" width="280" height="56" rx="10" fill="#fff" stroke="#1F3A68" stroke-width="3"/>
  <path d="M150 210 l30 18 l30 -18" fill="#1F3A68"/>
  <rect x="56" y="150" width="248" height="58" rx="10" fill="#fff" stroke="#1F3A68" stroke-width="3"/>
  <path d="M152 150 l28 18 l28 -18" fill="#1F3A68"/>
  <rect x="72" y="92" width="216" height="56" rx="10" fill="#fff" stroke="#1F3A68" stroke-width="3"/>
  <path d="M154 92 l26 17 l26 -17" fill="#1F3A68"/>
  <path d="M84 132 h192 M68 192 h224 M52 250 h256" stroke="#C9D3E3" stroke-width="2" stroke-dasharray="6 6"/>
  <g transform="translate(262 70) rotate(12)">
    <rect x="0" y="0" width="64" height="40" rx="6" fill="#FFC845" stroke="#1F3A68" stroke-width="2"/>
    <circle cx="12" cy="20" r="4" fill="#DCE6F5" stroke="#1F3A68" stroke-width="1.5"/>
    <path d="M24 15 h30 M24 25 h20" stroke="#1F3A68" stroke-width="2.5" stroke-linecap="round"/>
  </g>
  <path d="M30 60 q40 -30 80 0 t80 0" fill="none" stroke="#E2403A" stroke-width="3" stroke-dasharray="5 6" stroke-linecap="round"/>
</svg>"""


# ---------- build ----------

def tulis(path_url: str, isi: str):
    rel = path_url.strip("/")
    out = ROOT / rel / "index.html" if rel else ROOT / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(isi, encoding="utf-8")


def main():
    # tanggal hari ini menurut WIB; BUILD_DATE=YYYY-MM-DD hanya untuk uji coba lokal
    hari_ini = (datetime.strptime(os.environ["BUILD_DATE"], "%Y-%m-%d").date() if os.environ.get("BUILD_DATE")
                else datetime.now(ZoneInfo("Asia/Jakarta")).date())
    semua = [baca_post(p) for p in sorted((ROOT / "content/posts").glob("*.md"))]
    # hanya terbitkan artikel berstatus publish dan bertanggal hari ini atau sebelumnya
    posts = sorted([p for p in semua if p["status"] == "publish" and p["date"] <= hari_ini],
                   key=lambda p: (p["date"], p["slug"]), reverse=True)

    slug_terlihat = set()
    for p in posts:
        if p["slug"] in slug_terlihat:
            raise SystemExit(f"Slug ganda: {p['slug']}")
        slug_terlihat.add(p["slug"])

    # beranda
    home = (ROOT / "templates/home.html").read_text(encoding="utf-8")
    home = (home.replace("{{WA_LINK}}", WA_LINK).replace("{{WA_ICON}}", WA_ICON)
                .replace("{{LATEST_POSTS}}", daftar_post(posts[:3]))
                .replace("{{PRODUCT_PHOTO}}", foto_produk())
                .replace("{{FAQ}}", faq_html()))
    org = {
        "@context": "https://schema.org",
        "@type": "ClothingStore",
        "name": NAMA,
        "url": SITE,
        "hasMap": MAPS_URL,
        "openingHoursSpecification": [{"@type": "OpeningHoursSpecification",
            "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            "opens": "09:00", "closes": "19:00"}],
        "address": {"@type": "PostalAddress",
                    "streetAddress": "Bawan RT.02/RW.10, Dusun IV, Mrisen",
                    "addressLocality": "Juwiring, Klaten",
                    "addressRegion": "Jawa Tengah",
                    "postalCode": "57472",
                    "addressCountry": "ID"},
        "telephone": "+" + WA_NOMOR,
        "description": "Konveksi seragam TK dan PAUD: seragam nasional, muslim, olahraga, dan kotak-kotak. Minimal order 25 pcs.",
        "logo": SITE + "/assets/img/logo-512.png",
        "image": SITE + "/assets/img/og-default.jpg",
        "contactPoint": {"@type": "ContactPoint", "telephone": "+" + WA_NOMOR,
                         "contactType": "sales", "availableLanguage": "id"},
    }
    website = {"@context": "https://schema.org", "@type": "WebSite", "name": NAMA, "url": SITE + "/",
               "inLanguage": "id-ID"}
    produk = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": "Seragam Nasional TK",
        "description": "Seragam nasional TK: kemeja putih, rompi biru dengan badge TK, dasi atau dasi kupu-kupu, rok lipit atau celana pendek, dan topi. Minimal order 25 pcs.",
        "image": [SITE + "/assets/img/produk.webp"] + [SITE + f"/assets/img/seragam-tk-{i}.webp" for i in range(1, 5)],
        "brand": {"@type": "Brand", "name": NAMA},
        "offers": {"@type": "AggregateOffer", "priceCurrency": "IDR", "lowPrice": "70000",
                   "highPrice": "100000", "availability": "https://schema.org/InStock",
                   "seller": {"@type": "Organization", "name": NAMA},
                   "eligibleQuantity": {"@type": "QuantitativeValue", "minValue": 25, "unitText": "pcs"}},
    }
    video = {
        "@context": "https://schema.org",
        "@type": "VideoObject",
        "name": "Contoh seragam nasional TK Konveksi Hasan",
        "description": "Video contoh seragam TK putri dan putra: kemeja putih, rompi biru, dasi, rok lipit atau celana pendek, dan topi.",
        "thumbnailUrl": SITE + "/assets/img/reel-poster.webp",
        "contentUrl": SITE + "/assets/video/seragam-tk-reel.mp4",
        "uploadDate": "2026-11-12",
        "duration": "PT24S",
    }
    tulis("/", layout(
        title="Konveksi Seragam TK, Min. Order 25 pcs | Konveksi Hasan",
        description="Konveksi seragam TK dan PAUD: nasional, muslim, olahraga, kotak-kotak. Rp70 ribu sampai Rp100 ribu per set, minimal order 25 pcs.",
        path="/", body=home, aktif="beranda", jsonld=[org, website, produk, faq_jsonld(), video],
        og_alt="Contoh seragam nasional TK buatan Konveksi Hasan"))

    # blog index
    blog_body = f"""<section class="halaman-kepala">
  <div class="wadah">
    <nav class="remah" aria-label="Remah roti"><a href="/">Beranda</a> / Blog</nav>
    <h1>Blog seragam TK</h1>
    <p>Panduan memesan, memilih ukuran, dan merawat seragam TK untuk sekolah dan orang tua.</p>
  </div>
</section>
<section class="bagian bagian-putih" style="padding-top:48px">
  <div class="wadah">{daftar_post(posts, "h2")}</div>
</section>"""
    blog_ld = [{
        "@context": "https://schema.org", "@type": "CollectionPage", "name": "Blog Seragam TK",
        "url": SITE + "/blog/", "inLanguage": "id-ID",
        "mainEntity": {"@type": "ItemList", "itemListElement": [
            {"@type": "ListItem", "position": i + 1, "url": f"{SITE}/blog/{p['slug']}/", "name": p["title"]}
            for i, p in enumerate(posts)]},
    }, {
        "@context": "https://schema.org", "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Beranda", "item": SITE + "/"},
            {"@type": "ListItem", "position": 2, "name": "Blog", "item": SITE + "/blog/"},
        ],
    }]
    tulis("/blog/", layout(title=f"Blog Seragam TK: Panduan Pesan & Ukuran | {NAMA}"[:60].rstrip(" |"),
                           description="Kumpulan panduan seragam TK dari Konveksi Hasan: cara pesan untuk sekolah, minimal order, harga, pilihan ukuran, dan tips merawat seragam anak.",
                           path="/blog/", body=blog_body, aktif="blog", jsonld=blog_ld))

    # hapus folder artikel lama yang tidak (lagi) terbit, mis. hasil uji coba BUILD_DATE
    terbit = {p["slug"] for p in posts}
    for folder in (ROOT / "blog").iterdir():
        if folder.is_dir() and folder.name not in terbit:
            for f in folder.iterdir():
                f.unlink()
            folder.rmdir()

    # sampul artikel (dibuat ulang tiap build; hasilnya sama selama judul dan foto sama)
    for p in posts:
        cover.buat(p["slug"], p["title"], p["foto"])
    for f in (ROOT / "assets/img/blog").glob("*.jpg"):
        if f.stem not in terbit:
            f.unlink()

    # halaman artikel
    for p in posts:
        path, isi = halaman_post(p, posts)
        tulis(path, isi)

    # 404
    body404 = f"""<section class="halaman-kepala"><div class="wadah">
<h1>Halaman tidak ditemukan</h1>
<p>Halaman ini tidak ada atau sudah dipindah. Buka beranda untuk melihat seragam dan cara pesan.</p>
<p><a class="tombol tombol-garis" href="/">Ke beranda</a></p>
</div></section>"""
    (ROOT / "404.html").write_text(
        layout(title=f"Halaman tidak ditemukan | {NAMA}", description="Halaman yang kamu cari tidak ditemukan di konveksihasan.com.",
               path="/404.html", body=body404, noindex=True),
        encoding="utf-8")

    # sitemap + robots
    urls = [(SITE + "/", hari_ini), (SITE + "/blog/", posts[0]["date"] if posts else hari_ini)]
    urls += [(f"{SITE}/blog/{p['slug']}/", p["date"]) for p in posts]
    gambar_home = ["produk.webp"] + [f"seragam-tk-{i}.webp" for i in range(1, 5)]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
          'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">']
    gambar_post = {f"{SITE}/blog/{p['slug']}/": [SITE + p["sampul"], f"{SITE}/assets/img/foto/{p['foto_isi']}"]
                   for p in posts}
    for u, d in urls:
        extra = "".join(f"<image:image><image:loc>{g}</image:loc></image:image>" for g in gambar_post.get(u, []))
        if u == SITE + "/":
            extra = "".join(f"<image:image><image:loc>{SITE}/assets/img/{g}</image:loc></image:image>"
                            for g in gambar_home)
        sm.append(f"  <url><loc>{u}</loc><lastmod>{d.isoformat()}</lastmod>{extra}</url>")
    sm.append("</urlset>")
    (ROOT / "sitemap.xml").write_text("\n".join(sm) + "\n", encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nDisallow: /wp-content/\nDisallow: /wp_old/\n\nSitemap: {SITE}/sitemap.xml\n",
        encoding="utf-8")

    print(f"Build selesai: {len(posts)} artikel terbit, {len(semua) - len(posts)} terjadwal/draft.")


if __name__ == "__main__":
    main()
