# Ses (TTS) seçenekleri

Örnek metin: "On Ağustos, bin altı yüz yirmi sekiz. İsveç Kralı'nın gururu Vasa, ilk seferine çıkıyor.
Sence suçlu kimdi: ölmüş usta mı, ölçüleri veren Kral mı?" — telaffuz puanı whisper ile ölçüldü
(baştaki "On Ağustos"u whisper bazı kayıtlarda hiç yazmadı; puanlar karşılaştırma içindir).

## Onaylı ses havuzu — 7 sesin hepsi alternatif olarak onaylandı (kayıt: `docs/voices.json`)

Deneme dosyası: ses_karsilastirma.mp3 (sıra = çan sayısı).

| # | Ses | Tür | Telaffuz | Not |
|---|---|---|---|---|
| 1 | TÜRKÇE ERKEK SES | Fish, erkek, olgun | %89 | Şu an kullandığımız; tok, sakin |
| 2 | ERKEK SES | Fish, erkek, orta yaş | %91 | Derin, anlatıcı tonu; "Vasa"yı "vaza" dedi |
| 3 | TURKCE5 | Fish, erkek | %89 | Yumuşak; "Ağustos"u yuttu |
| 4 | haji | Fish, erkek, olgun | %89 | Sakin; "Ağustos"u yuttu |
| 5 | Hayvansever Ses | Fish, erkek, genç | %96 | Net, belgesel/sunucu tonu |
| 6 | Aylin | Fish, kadın | %100 | En temiz telaffuz |
| 7 | EMA Lightning | Yerel, erkek | %91 | Ücretsiz, hızlı; tek ses, duygu yok |

Fish kütüphanesindeki gerçek kişi / dizi karakteri klonları (siyasetçiler, Atatürk, dizi karakterleri,
gerçek isimli sesler) bilerek listeye alınmadı ve dosyaları silindi.

## Hesap / API anahtarı gerektirenler (anahtar GitHub Secret olarak eklenirse Fish gibi çalışır)
| Servis | Türkçe ses | Artı | Eksi |
|---|---|---|---|
| ElevenLabs (Multilingual) | Geniş ses kütüphanesi | Türkçede en doğal tonlama, duygu | Ücretli plan gerekir |
| Microsoft Azure Neural TTS | tr-TR-AhmetNeural (erkek), EmelNeural (kadın) | Rakam, ğ, soru tonlaması çok temiz; ücretsiz aylık kota | Biraz "resmî" |
| Google Cloud TTS | tr-TR (WaveNet / Chirp HD) | Bu ortamdan erişilebiliyor; ücretsiz aylık kota | Ses seçeneği az |
| Kendi sesin | — | En doğal, en güvenilir; izleyici bağı | Kayıt zahmeti |
