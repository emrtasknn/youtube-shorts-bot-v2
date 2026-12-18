# Kalite Raporu — Franklin Keşif Seferi (1845)

**Durum: TEKNİK OLARAK TAMAMLANDI — YAYIN ONAYI VERİLMEDİ.**
Kritik teknik hata yok. Ancak yayından önce kullanıcının yapması gereken 3 kontrol var (bkz. §6). Video YouTube'a yüklenmedi.

## 1. Teslim edilen dosyalar

| Dosya | Durum |
|---|---|
| `research.md` | 12 olayın doğrulaması, belirsizlikler, kaynakça |
| `script.md`, `scenes.json` | 64 sahne, 10 bölüm, 1.491 kelime (kaynak: `production/episode.py`) |
| `assets/` | 49 üretilmiş görsel, 24 arşiv görseli (`assets/archive/credits.json`), 9 kullanıcı görseli |
| `audio/` | 187 anlatım satırı, voice/music/sfx stem'leri ve mix |
| `subtitles.srt` | 219 altyazı, Türkçe; sayılar rakamla |
| `thumbnail.png` | 1280×720; mobil önizleme `production/build/thumbnail_mobile_preview.png` |
| `final.mp4` | 13:08, 811 MB. GitHub'ın 100 MB sınırını aştığı için repoda değil (bkz. §7) |
| `youtube_metadata.md` | 5 başlık + önerilen başlık, açıklama, kaynakça, etiketler, bölümler |

## 2. Teknik QC (`production/qc.py final` → `production/build/qc_final.json`)

| Kontrol | Hedef | Sonuç |
|---|---|---|
| Süre | 10–15 dk (hedef 12–13) | **13:08** ✅ (biraz uzun, aralık içinde) |
| Çözünürlük / codec | 1920×1080, H.264 | 1920×1080, H.264 High, yuv420p, 24 fps ✅ |
| Video bit hızı | YouTube önerisi | CRF 21, en fazla 8 Mbps ✅ |
| Ses | dengeli mix | AAC 192k, 48 kHz stereo ✅ |
| Ses yüksekliği | −14 LUFS | **−14.0 LUFS**, true peak −2.7 dBTP ✅ |
| Donmuş görüntü (>4 sn) | yok | yok ✅ |
| Sessizlik (>2.5 sn, −45 dB) | yok | yok ✅ |
| Siyah bölümler | sadece kasıtlı | 7× ~1.25 sn (bölüm geçişleri, `dip_black`) + 5.6 sn kapanış kartı ✅ kasıtlı |
| Anlatımsız boşluk >3 sn | sadece kasıtlı | 1 adet, 0:39'da 7.5 sn = başlık kartı ✅ kasıtlı |
| Altyazı izi | gömülü + SRT | mov_text (tur) + `subtitles.srt` ✅ |
| Kare başına görüntü süresi | çok uzun durağan kare olmamalı | ort. 7.6 sn, en uzun 17 sn ✅ (düzeltme sonrası; önceki en uzun 32 sn) |

## 3. Anlatım QC (Whisper "small" ile geri okuma → `production/build/qc_lines.json`)
- 187 satırın tamamı seslendirildi. Ses: VoxCPM2 ile tasarlanmış ve klonlanmış tek bir derin erkek anlatıcı; satırlar arasında perde 79–95 Hz.
- Benzerlik medyanı 0.86. Düşük skorların çoğu yanlış alarm: Whisper sayıları rakamla yazıyor ("1845" ↔ "bin sekiz yüz kırk beş") ve özel isimleri farklı heceliyor.
- Gerçek telaffuz hatası olan 5 satır yeni seed ile yeniden üretildi (S02_1 "Ağır", S14_0, S15_0, S52_0, S55_0 "Gemi … sağlamdı"). Hepsi yeniden kontrol edildi.
- Tempo: ham konuşma ~2.8 kelime/sn idi. Perdeyi koruyan %8 yavaşlatma uygulandı; ham satırlar `production/build/lines_raw/` içinde (git dışı).
- Kalan bilinen küçük sapmalar: İngilizce isimler fonetik okunuyor (Crozier→"Krozyır", Gjoa Haven→"Coa Heyvın"); bu kasıtlı. "Terror" bazı yerlerde "Terör" gibi duyulabilir.

## 4. Görsel QC
- 50 üretilmiş görselin tamamı kontak sayfalarında incelendi. 11'i yeniden üretildi; yeniden üretimden sonra da hatalı çıkan g20 (Beechey mezarları) atıldı ve sahnede gerçek Beechey Adası fotoğrafı kullanıldı. Reddedilenler: `assets/generated/rejected/` (git dışı).
- Avatar hiçbir karede yüzüyle görünmüyor (arkadan/POV). Final kontak sayfası `production/build/contact_*.jpg` ile doğrulandı.
- Etiketler her karede var: CANLANDIRMA (yapay zekâ), ARŞİV (gerçek dönem belgesi/eseri), GÜNÜMÜZ (modern fotoğraf), HARİTA. İlk 7 saniyede yapay zekâ açıklaması gösteriliyor.
- Kabul edilen küçük kusurlar: g02'de siste soluk fazladan gemi silüetleri var; g17'deki mekân dönem gemisi için biraz geniş. Gemiler görsel olarak Erebus ve Terror diye ayırt edilemiyor; ikisi de "1840'lar üç direkli gemi" olarak üretildi.

## 5. Tarihsel doğruluk
- 12 olayın doğrulaması ve kaynakları `research.md` §1'de.
- Brifingdeki bir hata düzeltildi: gemileri 105 kişi terk etti; sefere 129 kişi çıktı.
- Belirsizlikler anlatımda açıkça "bilmiyoruz / belki / tartışılıyor" diye veriliyor: kurşunun payı, Crozier'in akıbeti, son aylar.
- İnuit sözlü tarihi doğrulanmış tanıklık olarak sunuluyor (Rae 1854, Kamookak, enkazların bulunması, yamyamlık iddiasının kemik analizleriyle doğrulanması).

## 6. Yayından önce kullanıcı kontrolü gereken konular (yayın engeli)
1. **Kullanıcının sağladığı su altı fotoğrafları (u02, u14, u15):** Görünüşe göre Parks Canada kaynaklı. Kullanım izni ve künye doğrulanmadı.
2. **Videonun tamamının izlenmesi:** Otomatik kontroller dinlemenin yerini tutmaz. Müzik/SFX dengesi ve anlatım tonu bir insan tarafından dinlenmeli.
3. **YouTube "değiştirilmiş veya sentetik içerik"** kutusu işaretlenmeli (bkz. `youtube_metadata.md`).

## 7. Sınırlamalar ve eksik servisler
- **Yapay zekâ videosu yok:** Ücretli video API'si yok, vidIQ kredisi 28 ve yetersizdi. Tüm canlandırmalar yerel SDXL-Turbo ile üretilmiş durağan görseller. Hareket Ken Burns, kar/sis/gren efektleri ve geçişlerle sağlandı.
- **Ses:** Anlatıcı yerel VoxCPM2 (Apache-2.0) ile üretildi. Müzik ve SFX prosedürel olarak sentezlendi; lisans sorunu yok ama kütüphane kalitesinde değil.
- **Birincil kaynaklar:** Parks Canada, Royal Museums Greenwich ve LAC bu ortamdan erişilemedi. Doğrulama Wikipedia tam metinleri ve onların atıf yaptığı kaynaklar üzerinden yapıldı.
- **Dosya boyutu:** `final.mp4` (811 MB) GitHub'ın dosya sınırını aştığı için git dışında. Aynı girdilerle `production/render.py` ile yeniden üretilebilir (timeline → audio → video → mux, ~40 dk).
- **Repo herkese açık:** Telif hakkı korumalı olduğu için videoda kullanılmayan kullanıcı görselleri (AMC "The Terror" kareleri u04/u09/u12 ve u10/u11/u13) son committe takipten çıkarıldı; önceki committerde hâlâ duruyorlar. Geçmişten silinmeleri force-push gerektirir ve kullanıcı onayı bekliyor.

## 8. Yeniden üretim
```
cd production
python episode.py                                # scenes.json + script.md
python tts_vox.py lines ../audio/narrator_reference.wav
python qc.py lines
python render.py timeline && python render.py audio && python render.py video 4 && python render.py mux
python qc.py final
python thumbnail.py ../assets/generated/thumbnail_bg.png && python metadata.py
```
