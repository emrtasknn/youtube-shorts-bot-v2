# Studio V3 — konu + insan seçimi görseller + EMA seslendirme

Studio, eski otomatik hattın (M0–M39) yanına kurulmuş **yarı otomatik** bir üretim akışıdır.
Amaç tek: izleyiciyi tutan, kurgusu düzgün tarih Shorts'u. Eski hat silinmedi;
`python -m app telegram-poll` ile hâlâ çalışır (aynı bot token'ını aynı anda yalnızca biri dinleyebilir).

## Akış

```
(opsiyonel) kendi fotoğrafların ─► 📥 görsel havuzu (açıklama = fotoğrafta ne var)
      │
/yeni <konu>  ─► LLM metni + sahne/görsel listesi yazar (Groq → Gemini yedek)
      │           havuzdaki fotoğraflar g1..gN olur, hikâye onların etrafında kurulur
      │           düzenle: "5: yeni cümle" · "5 -> 3" · "g3: açıklama" · "düzelt: istek"
      ▼
✅ Metni onayla
      │
      ▼
Görseller: fotoğrafları sırayla gönder (ya da açıklamaya numara yaz: "3")
      │    eksikler için 🔎 → Wikimedia'dan 3 aday, dokunarak seç
      ▼
🎬 Render ─► local: bot alt süreç başlatır   |   github: workflow_dispatch (studio-render.yml)
      │       EMA Lightning (yedek: Fish Audio, Piper) → kurgu → müzik/efekt → mp4 + 2 thumbnail
      │       YouTube'a GİZLİ yükler (etiketler, thumbnail, açıklama + görsel kaynakları)
      ▼
Telegram'a önizleme + başlık/açıklama/etiket/yorum
      │
      ▼
🚀 Yayınla → herkese açık + yorum · ⏰ Planla → YouTube o saatte açar · 🔁 Yeniden render · 🗑 İptal
```

## Neden böyle

| Eski hattaki sorun | Studio çözümü |
| --- | --- |
| `zoompan` tam piksele yuvarlıyor → titreme, 1080'e kırpılmış görsele zoom → bulanıklık | Her kare OpenCV `warpAffine` ile alt-piksel hassasiyetinde, orijinal çözünürlükten çiziliyor |
| Yatay arşiv fotoğrafları ortadan 9:16 kırpılıyor | Yatay görseller "kart" düzeninde (bulanık arka plan + çerçeve), dikeyler tam ekran; yüz tespiti ile odak |
| Altyazı toplam süreye harf sayısıyla dağıtılıyor, İngilizce stopword vurgusu | Her satır ayrı seslendiriliyor (satır senkronu kesin). Kelime zamanları **EMA Lightning'in kendisinden** geliyor (sesi üreten kare planından, 40 ms hassasiyet) ve bilinen metne hizalanıyor (`app/studio/align.py`). EMA dışı bir yedek ses kullanılırsa **faster-whisper** gerçek sesten zaman çıkarıyor; o da yoksa hece ağırlığı. O anki kelime sarı |
| M10–M13 optimizasyon/deney/karar katmanları video kalitesi oturmadan üretimi yönlendiriyor | `LEGACY_INTELLIGENCE_ENABLED=false` (varsayılan): eski hatta karar, konu seçimi, deney ve optimizasyon override'ları yok sayılıyor. Studio bu katmanları hiç kullanmıyor |
| Docker'da Arial yok | Poppins (OFL) repoda: `app/studio/assets/fonts` |
| Pexels modern stok, Wikimedia gürültülü, üstüne doğrulayıcı katmanları | Görseli insan verir; eksikler için aday gösterilir, insan seçer |
| Kurgu dili yok | Kesmede zoom-punch + flash + whoosh, sepia/altın/soğuk grade, grain, vinyet, üst bağlam etiketi, dev "kart" anı, loop'lu kapanış, arka plan müziği (kütüphaneden parça ya da telefonda duyulan melodik prosedürel altyapı, `app/studio/assets/music/README.md`) + otomatik ducking, -14 LUFS |

## Kurulum

### Ortam değişkenleri (mevcutlara ek)

| Değişken | Varsayılan | Açıklama |
| --- | --- | --- |
| `STUDIO_RENDER_MODE` | `local` | `github`: render'ı GitHub Actions'ta yap (Render.com free/starter için önerilir) |
| `STUDIO_GITHUB_REPO` | | `emrtasknn/youtube-shorts-bot-v2` |
| `STUDIO_GITHUB_TOKEN` | | Fine-grained PAT, bu repoda **Actions: Read and write** |
| `STUDIO_GITHUB_REF` | `main` | Workflow'un çalışacağı branch |
| `STUDIO_TTS` | `ema,fish` | Sırayla denenecek TTS'ler: `ema`, `fish`, `piper` |
| `STUDIO_PIPER_MODEL_DIR` | | Piper (sherpa-onnx) model klasörü — son çare |
| `STUDIO_EMA_SPEED` | `1.0` | EMA konuşma hızı (0.25–4) |
| `STUDIO_EMA_SEED` | `0` | Aynı seed = yeniden render'da aynı ses; `-1` = her seferinde farklı |
| `STUDIO_EMA_DEVICE` | `auto` | `auto` · `cpu` · `cuda` |
| `STUDIO_LLM` | `groq,gemini` | Metin yazarı sırası |
| `STUDIO_GEMINI_MODEL` | | Studio'nun Gemini modeli; boş = `GEMINI_MODEL` |
| `STUDIO_GROQ_MODEL` | | Studio'nun Groq modeli; boş = `GROQ_MODEL` |
| `STUDIO_ALIGN_MODEL` | `base` | faster-whisper boyutu; sadece EMA dışı bir ses kullanılınca çalışır. Boş = kapalı, hece tahmini |
| `LEGACY_INTELLIGENCE_ENABLED` | `false` | Eski hattın M10–M13 override katmanlarını yeniden açar |
| `STUDIO_DIR` | `storage/studio` | Proje JSON'ları ve render çıktıları |
| `STUDIO_STORE` | `file` | `db`: projeler ve görsel havuzu `DATABASE_URL`'deki Postgres'te (yeniden başlatmada kaybolmaz; ücretsiz hostlarda şart) |
| `STUDIO_PUBLIC_URL` | | Webhook adresi; Render'da boş bırak (`RENDER_EXTERNAL_URL` kullanılır) |
| `TELEGRAM_WEBHOOK_SECRET` | | Webhook gizli anahtarı; boşsa bot token'ından türetilir |

Mevcut `TELEGRAM_*`, `YOUTUBE_*`, `GROQ_API_KEY`, `GEMINI_API_KEY`, `FISH_AUDIO_API_KEY` aynen kullanılır.
`TELEGRAM_ADMIN_USER_ID` doluysa bot sadece o kullanıcıya cevap verir.

### GitHub Actions (önerilen render yeri)

Repo → Settings → Secrets and variables → Actions:

* Secrets: `TELEGRAM_BOT_TOKEN`, `TELEGRAM_ADMIN_CHAT_ID`, `YOUTUBE_CLIENT_ID`,
  `YOUTUBE_CLIENT_SECRET`, `YOUTUBE_REFRESH_TOKEN`, `FISH_AUDIO_API_KEY` (yedek TTS)
* Variable (opsiyonel): `STUDIO_TTS` (örn. `ema,fish`)

Workflow: `.github/workflows/studio-render.yml`. Elle de tetiklenebilir; `project` girdisi
`app.studio.jobs.encode_payload(project)` çıktısıdır. Render sonrası mp4 3 gün artifact olarak saklanır.

### Telegram'sız onay (Claude ile)

Onay Telegram yerine başka bir yerden (örneğin Claude projesindeki konuşmadan) verilebilir:

1. `Studio Render` workflow'unu `notify=none` ile tetikle. Telegram'a hiçbir şey gitmez; video
   yine **gizli** yüklenir ve log'un sonunda tek satırlık
   `STUDIO_RESULT {"youtube_id": …, "title": …, "description": …, "tags": …, "warnings": …}`
   olur.
2. Karar `Studio Publish` workflow'u (`.github/workflows/studio-publish.yml`) ile verilir:
   `action=publish` (herkese açık + isteğe bağlı `comment`), `action=schedule` + `when`
   (`yarın 19:00`, `18:30`, `12.11 18:30` — `STUDIO_TIMEZONE` saatiyle — ya da ISO 8601),
   `action=delete`, `action=check` (token testi). Sonuç yine `STUDIO_RESULT` satırında.

Token'lar GitHub Secrets'ta kalır; tetikleyenin sadece Actions'ı çalıştırma izni olması yeterli.
Komut satırı karşılığı: `python -m app studio-publish --action schedule --video-id ID --when "yarın 19:00"`.

### Klip modu (hazır video klipler)

Proje JSON'unda `clips` doluysa (`["file:media/x/01.mp4", "url:https://…"]`) görsel motoru
devre dışı kalır: klipler sırayla oynar, toplam süreleri seslendirmeye eşitlenecek şekilde
birlikte hızlandırılır/yavaşlatılır, 9:16'ya kırpılır, kendi sesleri atılır. Üstüne EMA sesi,
müzik, karaoke altyazı (ASS, Poppins) ve kart anı eklenir; kapak ilk saniyelerden bir kareden
çıkar. 1,6×'ten fazla yavaşlatma ya da hızlandırma önizlemede uyarı olarak yazılır.
Klipleri Actions'a ulaştırmanın kolay yolu: `main`'den bir dal açıp klipleri o dala koymak ve
`Studio Render`'ı o dal (`ref`) ile tetiklemek; `file:` yolları depo köküne görelidir.

Görüntünün anlatımı takip etmesi için `clip_marks` ver: her satır için, birleştirilmiş
kliplerde o satırın görüntüsünün başladığı saniye (ör. `[2, 8, 12, 16, …]`). Her görüntü
parçası kendi satırlarının süresine göre ayrı ayrı esnetilir; aynı işareti paylaşan satırlar
tek parçayı paylaşır, ilk işaretten önceki görüntü atlanır. Boşsa klipler eşit esnetilir.

### Gemini sesi

`tts=gemini` (ya da `STUDIO_TTS=gemini,ema`) Gemini TTS ile seslendirir: EMA'dan çok daha
doğal Türkçe. `GEMINI_API_KEY` secret'ını kullanır. Ses `STUDIO_GEMINI_TTS_VOICE`
(varsayılan Charon), üslup `STUDIO_GEMINI_TTS_STYLE` (metnin önüne eklenen yönerge),
model `STUDIO_GEMINI_TTS_MODEL` (yedek: `STUDIO_GEMINI_TTS_FALLBACK_MODEL`) ile seçilir.
Kelime zamanları hizalayıcıdan (faster-whisper) gelir. 429/5xx cevaplarında bekleyip
yeniden dener; olmazsa zincirdeki sıradaki sese geçer.

### YouTube token'ı (YOUTUBE_REFRESH_TOKEN)

Render "YouTube OAuth token yenilenemedi: invalid_grant" derse token düşmüştür:

1. Google Cloud Console → APIs & Services → OAuth consent screen → **Publish app**
   ("Testing" modunda Google yenileme token'larını 7 günde iptal eder).
2. OAuth istemcisi **Desktop app** türünde olmalı (Credentials → Create credentials →
   OAuth client ID → Desktop app). Yeni istemci açtıysan ID/secret'ı da güncelle.
3. Kendi bilgisayarında: `python scripts/youtube_refresh_token.py` → tarayıcıda izin ver →
   ekrana yazılan token'ı GitHub → Settings → Secrets → Actions → `YOUTUBE_REFRESH_TOKEN`
   olarak kaydet (Render'da da tanımlıysa orada da güncelle).

Yükleme başarısız olsa da render boşa gitmez: önizleme, kapaklar ve metin yine Telegram'a
gelir, mesajda yüklemenin neden olmadığı yazar.

### Bot

```bash
pip install -e ".[studio]"          # bot + render
pip install -e ".[studio,ema]"      # + EMA Lightning (torch CPU ile)
pip install -e ".[studio,ema,align]" # + faster-whisper kelime hizalama
python -m app studio-bot
```

İki çalışma şekli var:

| Komut | Nerede | Not |
| --- | --- | --- |
| `python -m app studio-webhook` | **Ücretsiz** Render web service | Telegram mesajı servisi uyandırır; uyuduktan sonraki ilk cevap 30-60 sn gecikebilir. `STUDIO_STORE=db` + `DATABASE_URL` gerekir |
| `python -m app studio-bot` | Kendi bilgisayarın ya da ücretli worker | Long polling; sürekli açık kalmalı |

### Render.com (ücretsiz)

`render.yaml` ücretsiz bir web service tanımlar (`youtube-shorts-bot-v2-studio`):
Docker Command `python -m app studio-webhook` (`STUDIO_STORE=db` iken açılışta
`alembic upgrade head` kendisi çalışır; Render bu alanı kabuksuz çalıştırdığı için
`sh -c "… && …"` yazma), `STUDIO_STORE=db`,
`STUDIO_RENDER_MODE=github`. Render → New → Blueprint ile kurulur; `sync: false` olan
değerleri (token'lar, `DATABASE_URL`) panelden gir.

* **Veritabanı:** Render'ın ücretsiz Postgres'i 30 günde silinir. Supabase'in ücretsiz
  Postgres'i önerilir. Render IPv6'ya çıkamadığı için Supabase'de **Session pooler**
  bağlantı adresini kullan ve başını `postgresql+psycopg://` yap.
* Bot açılırken webhook'u kendisi kaydeder (`setWebhook`). Aynı token'ı başka bir program
  (eski hat ya da `studio-bot`) dinlememeli; `studio-bot` başlarsa webhook'u siler.
* Render yeniden deploy ederken ya da servis uyuduğunda açık projeler kaybolmaz (Postgres).

### Komut satırı

```bash
python -m app studio-script "Emu Savaşı"                     # LLM metin testi
python -m app studio-render --project-file p.json --no-upload --no-notify --tts piper
```

## Telegram komutları

| Komut | |
| --- | --- |
| `/yeni <konu>` | Yeni Short. Uzun metin de yapıştırılabilir: ilk satır konu, gerisi kaynak notu. Havuzda fotoğraf varsa metin onlarla kurulur |
| Fotoğraf (açık proje yokken) | 📥 Havuza girer; açıklamaya fotoğrafta ne olduğunu yaz ("Emu askerleri, 1932") |
| Albüm, açıklama `/yeni <konu>` | Fotoğraflar + konu tek seferde: albümün hepsi havuza girer ve metin hemen yazılır |
| Fotoğraf, açıklama `+ …` ya da `havuz …` | Açık proje varken bile fotoğrafı bir sonraki video için havuza koyar |
| `/havuz` · `/havuz temizle` | Havuzdaki fotoğrafları göster / boşalt |
| `/senaryo Başlık` + alt satırlarda metin | Kendi senaryon, yapay zekâ kullanılmaz: her cümle bir sahne olur, havuzdaki fotoğraflar sahnelere sırayla dağıtılır |
| `/metin` · `/gorseller` · `/durum` | Metni, görsel durumunu, proje durumunu göster |
| `/render` · `/iptal` | |
| `/analiz` · `/analiz <link>` | Yayınlanan Short'un izlenme analizi: ilk 3 saniyede kalanlar, en çok kaçılan 3 an ve o an okunan satır, sona kadar izleyenler, tekrar izlenme. YouTube Analytics izni (`yt-analytics.readonly`) gerekir; veriler yayından 24–48 saat sonra gelir |
| `/youtube` | YouTube bağlantısını test et: kanal adını ya da Google'ın hatasını gösterir (render beklemeden) |
| ⏰ Planla / `plan yarın 18:30` | Gizli yüklenmiş videoyu o saatte YouTube'un kendisi açar (`publishAt`, `STUDIO_TIMEZONE`, varsayılan Europe/Istanbul). Gizli videoya yorum eklenemez: yayından sonra 💬 Yorumu ekle |
| `5: yeni cümle` | 5. satırı değiştir (rakamları seslendirme için otomatik yazıya çevirir) |
| `5 -> 3` | 5. satır 3. görseli kullansın |
| `g3: açıklama` | 3. görselin açıklamasını/arama ipucunu değiştir |
| `düzelt: daha gerilimli yap` | Metni bütünüyle yeniden yazdır (gönderilen görseller korunur) |
| 🔁 Baştan yaz | Metni sıfırdan yazdır; senin fotoğrafların yine g1..gN olarak korunur |
| Fotoğraf | Sıradaki boş görsele; açıklamaya `3` yazarsan 3. görsele |

## Modüller

```
app/studio/
  models.py         Project / Line / Visual + JSON ProjectStore
  script_writer.py  kanal kurallı prompt, LLM JSON → Project
  llm.py            Groq + Gemini JSON istemcileri, yedekli
  tts.py            EMA Lightning (ses + kelime zamanları) / Fish Audio / Piper + satır satır ses izi
  align.py          faster-whisper kelime zaman damgaları → bilinen metne bulanık hizalama
  text.py           Türkçe sayı okuma, büyük harf, hece ağırlığı, altyazı parçalama
  visual_search.py  Wikimedia Commons aday araması
  render/planner.py satır zamanlaması → planlar (kamera hareketleri, kart anları)
  render/engine.py  kare çizici + plan başına ffmpeg
  render/audio.py   prosedürel altyapı, efektler, ducking'li miks
  render/music.py   müzik seçimi: kütüphane parçası / prosedürel / kapalı (Project.music)
  render/thumbnail.py dikey + yatay kapak
  render/pipeline.py uçtan uca render
  jobs.py           render + gizli yükleme + Telegram önizleme (local ve Actions ortak)
  publisher.py      YouTube: gizli yükle, etiket/thumbnail, yayınla, sil
  bot.py            Telegram akışı
  webhook.py        Telegram webhook sunucusu (ücretsiz hostlar için, ek bağımlılık yok)
  store_sql.py      Postgres'te proje + görsel havuzu (STUDIO_STORE=db)
```

## Bilinen sınırlar

* EMA Lightning (`ema-lightning` 1.1.x, model: huggingface.co/canberkkkkkk/ema-lightning) süreç
  içinde çalışır; ağırlıklar (~34 MB) ilk kullanımda Hugging Face'ten iner ve Actions'ta
  `~/.cache/huggingface` altında önbelleğe alınır. Tek ses vardır (klonlama / duygu yok).
  Model yüklenemez ya da hata verirse zincirdeki sıradaki TTS (Fish → Piper) devreye girer ve
  önizleme mesajında hangi sesin kullanıldığı yazar. CPU'da yaklaşık 6× gerçek zamandan hızlıdır.
* Linux'ta PyPI'deki torch CUDA paketleriyle ~1.5 GB iner; CPU makinede önce
  `pip install torch --index-url https://download.pytorch.org/whl/cpu` kurun (workflow böyle yapar).
* faster-whisper modeli ilk çalıştırmada Hugging Face'ten indirilir (Actions'ta önbelleğe alınır);
  sandbox'ta model indirilemediği için hizalama sahte tanıyıcıyla test edildi. Model yoksa ya da hata
  verirse render durmaz, hece tahminine düşer; önizleme mesajında `🔤 whisper (%)` / `syllable` yazar.
* Eski hattaki `ProviderPerformanceLearning` sağlayıcı yönlendirmesinin (reliability) parçası olduğu
  için kapatılmadı; metrics/learning/recommendation servisleri zaten hiçbir giriş noktasından çağrılmıyor.
* YouTube API yorum sabitlemeye izin vermez; yorum eklenir, sabitlemeyi uygulamadan yap.
  Shorts için özel thumbnail API'de her hesapta kabul edilmeyebilir; uyarı olarak bildirilir.
* Her gizli yükleme YouTube kotasından ~1600 birim harcar (günlük 10.000).
