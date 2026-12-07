"""Writes ../youtube_metadata.md using real chapter times from build/timeline.json."""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE.parent

TITLES = [
    "129 Kişi Kuzeye Gitti, Hiçbiri Dönmedi: Franklin Seferi'nin Gizemi",
    "Buzun Yuttuğu Gemiler: Franklin Seferi (1845) | Bir Garip Tarih",
    "Erebus ve Terror: 160 Yıl Kayıp Kalan İki Gemi",
    "Kuzey Kutbu'nda Kaybolan Sefer: Geriye Tek Bir Not Kaldı",
    "Zaman Yolcusu 1845'e Gidiyor: Franklin Seferi'nin Son Günleri",
]
BEST = 0
TAGS = ["franklin seferi", "franklin expedition", "hms erebus", "hms terror", "kuzeybatı geçidi",
        "northwest passage", "kuzey kutbu", "arktik", "tarih belgeseli", "türkçe belgesel", "gizemli tarih",
        "kayıp sefer", "1845", "victory point notu", "inuit", "batık gemi", "parks canada", "john franklin",
        "francis crozier", "kral william adası", "bir garip tarih", "zaman yolcusu", "tarih gizemleri"]


# Clean display names/artists (Commons "artist" fields contain HTML).
CREDIT = {
    "arctic_council": ("Arktik Konseyi Franklin'i aramayı planlıyor", "Stephen Pearce, 1851"),
    "beechey_island": ("Beechey Adası", "LawrieM"),
    "crew_1845": ("Franklin seferi subayları", "Richard Beard'dan sonra, 1851"),
    "crozier": ("Francis Crozier", "bilinmiyor"),
    "erebus_barge_2019": ("Erebus enkazı başında Parks Canada arkeoloji mavnası, 2019", "Kerry Raymond"),
    "erebus_bell": ("HMS Erebus'un çanı, Nattilik Miras Merkezi", "Kerry Raymond"),
    "erebus_model_ice": ("Buzdaki HMS Erebus maketi, Nattilik Miras Merkezi", "Kerry Raymond"),
    "erebus_terror_1845_iln": ("HMS Erebus ve HMS Terror, 1845", "Illustrated London News"),
    "erebus_terror_antarctic": ("Antarktika'da Erebus ve Terror", "John Wilson Carmichael"),
    "erebus_terror_nz_1841": ("Yeni Zelanda'da Erebus ve Terror, 1841", "John Wilson Carmichael"),
    "fitzjames": ("James Fitzjames, 1845", "Richard Beard"),
    "franklin_1845_dag": ("Sir John Franklin, 1845", "Richard Beard (dagerreyotip)"),
    "gore": ("Graham Gore, 1845", "Richard Beard"),
    "inuit_guardians": ("Gjoa Haven'lı İnuit koruyucular, 2019", "Kerry Raymond"),
    "john_rae": ("John Rae", "Hamilton Public Library, Local History & Archives"),
    "lady_jane": ("Lady Jane Franklin", "Amélie Romilly / J. M. Negelen"),
    "man_proposes": ("Man Proposes, God Disposes, 1864", "Edwin Landseer"),
    "map_route": ("Franklin seferinin rotası (harita)", "Hans van der Maarel"),
    "musin_erebus_ice": ("Buzdaki HMS Erebus, 1846", "François Etienne Musin, Royal Museums Greenwich"),
    "reward_poster": ("Franklin seferi için ödül ilanı, 1850", "Amirallik"),
    "terror_back_iceberg": ("Buzdağı yanında HMS Terror", "George Back"),
    "terror_plate": ("HMS Terror'dan sarı çiçekli tabak", "Oaktree b"),
    "terror_thrown_up": ("Buzun yukarı ittiği HMS Terror", "George Back'ten sonra"),
    "victory_point_note": ("Victory Point notu, 1847–1848", "bilinmiyor"),
}


def ts(t: float) -> str:
    t = int(t)
    return f"{t // 60}:{t % 60:02d}"


def main() -> None:
    tl = json.loads((HERE / "build/timeline.json").read_text())
    credits = json.loads((EP / "assets/archive/credits.json").read_text())
    used = set()
    for s in tl["scenes"]:
        for sh in s["shots"]:
            if sh["source"] == "archive":
                used.add(sh["id"])
    ch = [f"0:00 {tl['chapters'][0]['title']}"] + [f"{ts(c['t'])} {c['title']}" for c in tl["chapters"][1:]]
    img_credits = []
    for k in sorted(used):
        c = credits[k]
        name, artist = CREDIT.get(k, (c["title"].replace("File:", "").rsplit(".", 1)[0], "bilinmiyor"))
        lic = c["license"].strip()
        line = f"- {name} — {artist} — {lic}"
        if lic.upper().startswith("CC"):
            line += f" — {c['source']}"
        img_credits.append(line)
    desc = f"""1845'te Kuzeybatı Geçidi'ni bulmak için yola çıkan HMS Erebus ve HMS Terror, 129 kişiyle birlikte Arktik'te kayboldu. Geriye tek bir yazılı belge kaldı. Bu bölümde anonim bir zaman yolcusuyla 1845'e gidiyor; buzlara sıkışan gemileri, terk kararını, İnuit tanıklıklarını ve 2014–2016'da bulunan enkazları izliyoruz.

Bu video bir belgesel canlandırmasıdır: "CANLANDIRMA" etiketli görüntüler ve anlatıcı sesi yapay zekâ ile üretilmiştir; "ARŞİV" etiketli görseller dönemin gerçek belge ve eserleridir. Zaman yolcusu kurgusal bir anlatıcıdır.

⏱ BÖLÜMLER
{chr(10).join(ch)}

📚 KAYNAKÇA
- Parks Canada — Wrecks of HMS Erebus and HMS Terror National Historic Site
- Royal Museums Greenwich — Franklin Expedition koleksiyonu
- Victory Point notu (1847–1848), National Maritime Museum, Greenwich
- F. L. McClintock, The Voyage of the 'Fox' in the Arctic Seas (1859)
- O. Beattie & J. Geiger, Frozen in Time (1987)
- D. C. Woodman, Unravelling the Franklin Mystery: Inuit Testimony (1991)
- D. H. Eber, Encounters on the Passage: Inuit Meet the Explorers (2008)
- S. Mays & O. Beattie (2015), International Journal of Osteoarchaeology
- D. Stenton vd., University of Waterloo — DNA kimliklendirmeleri (2021–2026)
- Wikipedia: Franklin's lost expedition, HMS Erebus (1826), HMS Terror (1813)

🖼 GÖRSEL KÜNYELERİ (Wikimedia Commons)
{chr(10).join(img_credits)}
- Su altı ve enkaz fotoğrafları: © Parks Canada
- Müzik ve ses efektleri: bu bölüm için prosedürel olarak üretildi.

#FranklinSeferi #Tarih #BirGaripTarih
"""
    thumb_text = "129 GİTTİ\n0 DÖNDÜ"
    md = f"""# YouTube Paketi — Franklin Keşif Seferi (1845)

## Başlık alternatifleri
{chr(10).join(f"{i + 1}. {t}" for i, t in enumerate(TITLES))}

**Önerilen başlık:** {TITLES[BEST]}
Gerekçe: sayısal tezat (129 → 0) merak boşluğu yaratır; konu adını (Franklin Seferi) aramada yakalar; 70 karakterin altında.

## Thumbnail
- Dosya: `thumbnail.png` (1280×720)
- Metin: **{thumb_text.replace(chr(10), ' / ')}** — iki satır, büyük, yüksek kontrast; mobilde okunur.
- Görsel: buza sıkışmış bir sefer gemisi + sırtı dönük zaman yolcusu (yapay zekâ canlandırması; arşiv görüntüsü değildir).

## Açıklama
```
{desc}```

## Etiketler
{", ".join(TAGS)}

## Bölüm zamanları
{chr(10).join(ch)}

## Altyazı
`subtitles.srt` — Türkçe, cümle bazlı, seslendirme zamanlarından üretildi. MP4 içinde de yumuşak altyazı izi (tur) olarak gömülü. YouTube'a "Türkçe" altyazı olarak yüklenmeli.

## Yayın notları
- YouTube Studio'da **"Değiştirilmiş veya sentetik içerik"** kutusu işaretlenmeli (gerçekçi yapay zekâ canlandırmaları ve sentetik ses içerir).
- Yayın işlemi kullanıcı onayına bırakılmıştır; video yüklenmedi.
- Açıklamadaki "© Parks Canada" satırı, su altı fotoğrafları (u02, u14, u15) için izin ve künye doğrulandıktan sonra geçerlidir.
"""
    (EP / "youtube_metadata.md").write_text(md)
    print("metadata ok")


if __name__ == "__main__":
    main()
