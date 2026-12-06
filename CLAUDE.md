# Bir Garip Tarih — çalışma notları

Kanal: Türkçe tarih kanalı "Bir Garip Tarih" (@birgariptarihyt). Kullanıcıyla Türkçe konuş.

## Ses (TTS)
- Onaylı ses havuzu: `docs/voices.json` — kullanıcı 7 sesin hepsini onayladı (6 Fish + EMA).
  Varsayılan #1 TÜRKÇE ERKEK SES; kullanıcı başka birini isterse havuzdan seç.
- Ayrıntı ve karşılaştırma: `docs/ses-secenekleri.md`.
- Gerçek kişi / dizi karakteri ses klonu asla kullanılmaz. Fish aramasından gelen sesler sadece aday.
- Fish çıktısında telaffuzu faster-whisper ile kontrol et; bozuk kelimeyi yeniden ifade et.

## Kurallar
- Yapay zekâ görseli yok; Wikimedia Commons + lisans atfı (`credits.json`), çizim grafikleri (Natural Earth haritalar).
- Bilgileri doğrula, tek kaynaklı iddiaları yumuşat.
- YouTube'a sadece PRIVATE yükleme. Repo herkese açık: analiz verisi şifreli commit edilir.
- Müzik koyma; kullanıcı YouTube içinde ekliyor. SFX çeşitli ve sentetik olsun (`docs/shorts/vasa/sfx.py`).
