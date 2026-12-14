# Müzik kütüphanesi

Studio, Shorts'ların arkasına bu klasördeki parçalardan birini koyar. Klasör boşsa
kendi ürettiği (prosedürel, telifsiz) melodik altyapıyı kullanır.

## Parça nereden alınır

En güvenli kaynak **YouTube Ses Kitaplığı** (YouTube Studio → sol menü → Ses Kitaplığı).
Orada filtreden **"Atıf gerekli değil"** seçili parçaları indir: YouTube bu parçalar için
telif (Content ID) itirazı açmaz ve açıklamaya isim yazmak gerekmez.

TikTok/Instagram'da duyduğun popüler şarkıları buraya koyma: API ile yüklenen videoda
telif itirazı gelir, video sessize alınabilir ya da gelir paylaşımı kaybolur.

## Dosya adı = ruh hali

Dosyayı `ruhhali__parça-adı.mp3` biçiminde adlandır, örneğin:

- `merak__gizemli-kutu.mp3`
- `epik__buyuk-kesif.mp3`
- `duygusal__eski-mektup.mp3`
- `gerilim__karanlik-koridor.mp3`

Proje JSON'undaki `"music"` alanı neyin çalacağını seçer:

| `music` | Ne olur |
|---|---|
| `""` (boş, varsayılan) | Kütüphaneden bir parça (`ozel/` hariç); aynı proje her render'da aynı parçayı alır |
| `"merak"` | Adında "merak" geçen parçalardan biri |
| `"epik__buyuk-kesif"` | O parça |
| `"procedural"` | Üretilen melodik altyapı |
| `"off"` | Müzik yok (efektler kalır) |

mp3, wav, ogg, m4a, flac ve opus çalışır. Kısa parçalar yumuşak geçişle döngüye alınır;
seviye otomatik eşitlenir ve konuşma başlayınca müzik kendiliğinden kısılır.

## `ozel/` klasörü

Noel şarkıları, savaş marşları, hüzünlü parçalar gibi her konuya uymayan parçalar
`ozel/` klasöründe durur. Bunlar otomatik seçilmez, sadece `"music"` alanında adı
yazılınca çalar (ör. `"christmas-village"`).

## Şu an kütüphanede olanlar (Aralık 2026, YouTube Ses Kitaplığı)

Dosyalar mono 128 kbps'e çevrildi ve en fazla 150 saniyeye kısaltıldı.

| Dosya | Sanatçı | Nerede |
|---|---|---|
| `merak__strange-stuff` | Matt Harris | genel |
| `gizem__from-russia-with-love` | Huma-Huma | genel |
| `tarihi__court-and-page` | Silent Partner | genel |
| `sakin__to-pass-time` | Godmode | genel |
| `epik__epic-battle-speech` | Wayne Jones | genel |
| `eglenceli__cartoon-bank-heist` | Doug Maxwell / Media Right Productions | genel |
| `noel__christmas-village` | Aaron Kenny | ozel |
| `noel__carol-of-the-bells` | Quincas Moreira | ozel |
| `savas__when-johnny-comes-marching-home` | Cooper Cannell | ozel |
| `huzunlu__melancholia` | Godmode | ozel |
| `duygusal__moonlight-sonata` | Beethoven | ozel |
