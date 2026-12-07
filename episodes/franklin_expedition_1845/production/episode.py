"""Single source of truth for the episode: narration, shots and prompts.

`python episode.py` writes ../scenes.json and ../script.md.
Shot sources:
  gen:<id>      image generated locally (SDXL-Turbo), labelled CANLANDIRMA
  arc:<name>    Wikimedia Commons archive file in assets/archive (see credits.json)
  usr:<name>    image supplied by the channel owner, assets/user
"""
from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EP = HERE.parent

AVATAR = "lone man seen from behind in a long dark wool greatcoat and scarf"
ERA = "1840s"
SHIP = "1840s three-masted wooden naval ship"
STYLE = "cold blue tones"

# Labels shown in the corner of the frame.
L_GEN = "CANLANDIRMA"
L_TODAY = "GÜNÜMÜZ"

# (name, label) for non-generated sources
ARC = {
    "erebus_terror_1845_iln": "ARŞİV · Illustrated London News, 1845",
    "franklin_1845_dag": "ARŞİV · Sir John Franklin, dagerreyotip, 1845",
    "victory_point_note": "ARŞİV · Victory Point notu, 1847–1848",
    "crozier": "ARŞİV · Francis Crozier",
    "fitzjames": "ARŞİV · James Fitzjames, 1845",
    "gore": "ARŞİV · Graham Gore, 1845",
    "lady_jane": "ARŞİV · Lady Jane Franklin",
    "man_proposes": "ARŞİV · E. Landseer, 1864 (sanatçı yorumu)",
    "arctic_council": "ARŞİV · S. Pearce, Arktik Konseyi, 1851",
    "erebus_terror_nz_1841": "ARŞİV · J. W. Carmichael, Erebus ve Terror, 1841",
    "musin_erebus_ice": "ARŞİV · F. E. Musin, Buzdaki Erebus, 1846 (sanatçı yorumu)",
    "erebus_bell": "GÜNÜMÜZ · Erebus'un çanı, Gjoa Haven, 2019",
    "erebus_barge_2019": "GÜNÜMÜZ · Erebus enkazı üzerinde Parks Canada, 2019",
    "erebus_model_ice": "GÜNÜMÜZ · Buzdaki Erebus maketi, Gjoa Haven",
    "terror_back_iceberg": "ARŞİV · George Back, HMS Terror, 1836–37",
    "terror_thrown_up": "ARŞİV · Buzun sıkıştırdığı HMS Terror, 1837",
    "erebus_terror_antarctic": "ARŞİV · J. W. Carmichael, Antarktika'da Erebus ve Terror",
    "beechey_island": "GÜNÜMÜZ · Beechey Adası mezarları",
    "map_route": "HARİTA · Seferin tahmini rotası",
    "reward_poster": "ARŞİV · Ödül ilanı, 1850",
    "john_rae": "ARŞİV · John Rae",
    "inuit_guardians": "GÜNÜMÜZ · Gjoa Haven'lı İnuit koruyucular, 2019",
    "crew_1845": "ARŞİV · Sefer subayları, 1845",
    "terror_plate": "GÜNÜMÜZ · Terror'dan çıkarılan tabak",
    # user supplied
    "u01": L_GEN, "u03": L_GEN, "u07": L_GEN,
    "u02": "GÜNÜMÜZ · Arktik'te enkaz dalışı", "u05": "GÜNÜMÜZ · Enkazda arkeolojik dalış",
    "u14": "GÜNÜMÜZ · Enkaz içinden bir görüntü", "u15": "GÜNÜMÜZ · Parks Canada su altı arkeoloğu",
    "u06": "ARŞİV · Taş yığınındaki notun bulunuşu, 19. yy gravürü",
    "u08": "ARŞİV · F.-A. Biard, Buzdaki Erebus, 1846 (sanatçı yorumu)",
}

# Phonetic spellings used only for the TTS engine (subtitles keep the real spelling).
PHONETIC = {
    "Fitzjames": "Fitsceyms", "Crozier": "Krozyır", "Graham": "Greyım", "Gore": "Gor",
    "Beechey": "Biçi", "William": "Vilyım", "Braine": "Breyn", "Hartnell": "Hartnıl",
    "Torrington": "Torinktın", "Thames": "Tems", "Greenhithe": "Grinhayt", "Lancaster": "Lenkıstır",
    "Baffin": "Bafın", "Victory Point": "Viktıri Poynt", "Back Nehri": "Bek Nehri",
    "Adelaide": "Edıleyd", "Starvation Cove": "Starveyşın Kov", "Wilmot": "Vilmıt",
    "Crampton": "Kremptın", "Sammy": "Semi", "Louie": "Lui", "Kamookak": "Kamukak",
    "Gjoa Haven": "Coa Heyvın", "Parks Canada": "Parks Kanada", "Pelly": "Peli", "John": "Con",
    "James": "Ceyms", "Francis": "Frensis", "Jane": "Ceyn", "Lady": "Leydi", "Sir": "Sör",
    "Hobson": "Hapsın", "Rae": "Rey", "Fox": "Foks", "Orkney": "Orkni", "Disko": "Disko",
    "Amundsen": "Amundsın", "Simpson": "Simpsın", "Erebus": "Erebus", "Terror": "Teror",
    "Franklin": "Frenklin", "Victoria": "Viktorya",
}

# Each scene: id, chapter, narration, shots [(src, move)], sfx, music, transition, camera notes
# move: in | out | left | right | up | down | drift
SCENES: list[dict] = []
CHAPTERS = {
    1: "Soğuk Açılış", 2: "Günümüz ve Zaman Yolculuğu", 3: "1845 İngiltere'si",
    4: "Gemide Yaşam ve Keşif Hedefi", 5: "Buzun Mengenesi", 6: "Hayatta Kalma Mücadelesi",
    7: "Gemilerin Terk Edilmesi", 8: "Kayıp Mürettebatın İzinde", 9: "Enkazların Keşfi",
    10: "Dönüş ve Final",
}
GEN: dict[str, dict] = {}


def g(gid: str, prompt: str, seed: int = 11, video: str = "") -> str:
    GEN[gid] = {"prompt": prompt, "seed": seed, "video_prompt": video or ("slow cinematic camera move, " + prompt)}
    return f"gen:{gid}"


def scene(sid, ch, text, shots, *, camera, avatar, place, light, mood, sfx, music, transition="crossfade"):
    SCENES.append(dict(id=sid, chapter=ch, chapter_title=CHAPTERS[ch], narration=text, shots=shots,
                       camera=camera, avatar=avatar, place=place, lighting=light, atmosphere=mood,
                       sfx=sfx, music=music, transition=transition))


# ---------------------------------------------------------------- 1 SOĞUK AÇILIŞ
scene("S01", 1, "Burada iki gemi var. Kraliyet Donanması'nın en sağlam iki gemisi. İçlerinde hâlâ aylarca yetecek erzak bulunuyor. Ama şimdi ikisi de terk edilmiş.",
      [(g("g01", f"wide shot, {AVATAR}, standing on frozen sea ice looking at two {SHIP}s locked in pack ice in the distance, pale dawn, blowing snow, {STYLE}", 21), "in"),
       (g("g02", f"two {SHIP}s abandoned and locked in pack ice, empty decks, snow drifting over the bulwarks, no people, grey arctic dawn, {STYLE}", 5), "right")],
      camera="Geniş, arkadan; yavaş ileri itme", avatar="Kadrajın ortasında, sırtı dönük", place="Victoria Boğazı, Nisan 1848",
      light="Soluk şafak, düşük güneş", mood="Sessiz, ürkütücü", sfx=["wind_strong", "ice_creak"], music="drone_low", transition="fade_in")
scene("S02", 1, "Buzun üzerinde güneye uzanan izler var. Ağır kızakların izleri. Kızakların üstüne bağlanmış filikaların. Yüz beş adam, Arktik'in en soğuk baharında yürümeye başladı. Önlerinde yüzlerce kilometre buz ve taş vardı.",
      [(g("g03", "first-person view looking down at deep sledge runner tracks and many boot prints in snow leading south across sea ice toward the horizon, overcast arctic light, " + STYLE, 8), "up"),
       ("usr:u07", "in")],
      camera="POV, aşağıdan ufka tilt", avatar="POV (görünmez)", place="Kral William Adası açıkları", light="Bulutlu, düz ışık",
      mood="Gerilim", sfx=["wind_strong", "footsteps_snow"], music="drone_low")
scene("S03", 1, "Ve yola çıkan yüz yirmi dokuz kişiden hiçbiri evine dönemedi. Peki ne oldu? Zamanının en iyi donatılmış keşif seferi, nasıl iz bırakmadan kayboldu? Bunu öğrenmenin tek bir yolu var.",
      [(g("g04", "first-person view, dark leather gloved hands holding an ornate antique brass pocket watch with glowing blue light inside its face, snow falling, arctic ice background out of focus, " + STYLE, 3), "in")],
      camera="POV yakın plan, saat", avatar="Eller ve saat", place="Buz", light="Saatten gelen mavi ışık", mood="Merak",
      sfx=["clock_tick", "riser"], music="drone_rise", transition="flash_title")

# ---------------------------------------------------------------- 2 GÜNÜMÜZ
scene("S04", 2, "Ben bir zaman yolcusuyum. Adımı bilmenize gerek yok. Benim işim, tarihin cevapsız bıraktığı yerlere gitmek.",
      [("usr:u01", "in"),
       (g("g05", f"{AVATAR}, walking along a rocky arctic shoreline in summer, small modern Inuit hamlet with colorful houses in the distance, calm grey sea, present day, {STYLE}", 14), "left")],
      camera="Arkadan takip", avatar="Sırtı dönük, yürüyor", place="Nunavut, günümüz", light="Arktik yaz, soğuk gün ışığı",
      mood="Sakin, gizemli", sfx=["wind_soft", "waves_soft"], music="theme_soft")
scene("S05", 2, "Kanada'nın Nunavut bölgesinde, Kral William Adası'nın açıklarında, denizin dibinde iki gemi yatıyor. Biri on bir, diğeri yirmi dört metre derinlikte.",
      [("arc:erebus_barge_2019", "right"), ("usr:u02", "in")],
      camera="Su yüzeyinden su altına geçiş", avatar="Yok", place="Kraliçe Maud Körfezi, günümüz", light="Doğal",
      mood="Keşif", sfx=["waves_soft", "underwater"], music="theme_soft")
scene("S06", 2, "Yüz altmış yıldan uzun süre kimse onları bulamadı. Sonunda onlara giden yolu gösteren şey, bu topraklarda yaşayan İnuit'in kuşaklar boyunca anlattığı hikâyeler oldu.",
      [("arc:inuit_guardians", "in"),
       (g("g06", "vast empty arctic tundra coastline at golden hour, inukshuk stone figure in the foreground, sea with floating ice, present day, " + STYLE, 4), "right")],
      camera="Geniş çevre", avatar="Yok", place="Gjoa Haven çevresi", light="Altın saat", mood="Saygılı, merak",
      sfx=["wind_soft"], music="theme_soft")
scene("S07", 2, "Ama hikâyenin sonunu anlamak için başına gitmem gerekiyor. Saati geri çeviriyorum. Bin sekiz yüz kırk beş.",
      [(g("g07", "extreme close-up of an antique brass pocket watch, hands spinning backwards, glowing blue light, gloved fingers turning the crown, motion blur, dark background", 9), "in")],
      camera="Aşırı yakın plan, POV", avatar="Eller", place="Zaman geçişi", light="Mavi parlama", mood="Geçiş",
      sfx=["clock_tick", "whoosh_big"], music="rise_hit", transition="flash_white")

# ---------------------------------------------------------------- 3 1845
scene("S08", 3, "Thames Nehri, Greenhithe. On dokuz Mayıs bin sekiz yüz kırk beş sabahı.",
      [(g("g08", f"{AVATAR} on a crowded 1845 Thames quayside, two {SHIP}s moored, Victorian crowd in top hats, morning mist, warm sun", 31), "in"),
       ("arc:erebus_terror_1845_iln", "left")],
      camera="Arkadan, rıhtım üzerinde", avatar="Kalabalığın içinde, sırtı dönük", place="Greenhithe, Kent", light="Sabah sisi, sıcak güneş",
      mood="Umut, tören", sfx=["crowd_harbor", "gulls", "water_lap"], music="theme_warm")
scene("S09", 3, "İngiltere o yıllarda denizlerin hâkimi. Ama haritada hâlâ bir boşluk var: Atlantik'i Pasifik'e kuzeyden bağlayacağına inanılan Kuzeybatı Geçidi. Yüzyıllardır aranıyor. Ve şimdiye kadar kimse baştan sona geçemedi.",
      [(g("g09", "antique 1840s nautical chart of the Canadian Arctic archipelago on a wooden table, brass dividers, candle light, unexplored blank areas, ink, parchment, close-up", 2), "drift"),
       ("arc:map_route", "in")],
      camera="Masa üstü yakın plan", avatar="Yok", place="Amirallik", light="Mum ışığı", mood="Merak",
      sfx=["paper", "room_tone"], music="theme_warm")
scene("S10", 3, "Amirallik'te seksen iki yaşındaki John Barrow, bu geçidi bulmayı hayatının işi saymış. Bu sefer, onun son büyük hamlesi. Başında elli dokuz yaşındaki Sir John Franklin var. Kuzeyi daha önce de görmüş bir adam. Yıllar önceki bir kara seferinde açlıktan çizmelerinin derisini yediği anlatılır.",
      [("arc:franklin_1845_dag", "in")],
      camera="Portre üzerinde yavaş itme", avatar="Yok", place="Arşiv", light="Arşiv", mood="Ciddi",
      sfx=["room_tone"], music="theme_warm")
scene("S11", 3, "Yanında iki deneyimli kaptan var: Erebus'ta James Fitzjames, Terror'da ise daha önce Antarktika buzlarını görmüş İrlandalı Francis Crozier.",
      [("arc:fitzjames", "in"), ("arc:crozier", "in")],
      camera="Portreler", avatar="Yok", place="Arşiv", light="Arşiv", mood="Tanıtım", sfx=["room_tone"], music="theme_warm")
scene("S12", 3, "Gemiler de sıradan değil. Erebus ve Terror, düşman kıyılarını bombalamak için yapılmış, kalın gövdeli bomba gemileri. İkisi de birkaç yıl önce Antarktika'dan sağ salim dönmüştü. Terror ise daha da yaşlı: Bin sekiz yüz on üçte denize indirilmiş ve bin sekiz yüz on iki Savaşı'nda Amerikan kıyılarında çarpışmış bir gemi.",
      [("arc:erebus_terror_antarctic", "left"), ("arc:terror_back_iceberg", "in")],
      camera="Tablolar üzerinde pan", avatar="Yok", place="Arşiv", light="Arşiv", mood="Güç",
      sfx=["waves_mid", "ship_creak"], music="theme_warm")
scene("S13", 3, "Bu sefer için ikisine de demiryolundan alınmış birer lokomotif motoru takıldı. Pruvalar demir plakalarla güçlendirildi. Kamaraları ısıtan bir buhar sistemi, binden fazla kitaplık bir kütüphane ve üç yıl yetecek erzak var.",
      [(g("g10", "interior of an 1840s wooden ship hold with a converted railway steam locomotive engine installed, brass gauges, iron pistons, oil lamps, coal, sailors in 1840s navy clothing working, " + ERA, 17), "right"),
       (g("g11", "cramped 1840s ship officers' cabin with a wooden bookshelf full of leather books, oil lamp, small stove, frost on the porthole, " + ERA, 6), "in")],
      camera="İç mekân, yan kaydırma", avatar="Yok", place="Erebus, ambar", light="Yağ lambaları, sıcak", mood="Teknoloji, güven",
      sfx=["engine_steam", "ship_creak"], music="theme_warm")
scene("S14", 3, "Ambarlarda yaklaşık sekiz bin teneke konserve. O dönem için büyük bir yenilik. Ama bu konserveler, sefer kalkmadan yalnızca yedi hafta önce, aceleyle hazırlandı. Bu ayrıntıyı unutmayın.",
      [(g("g12", "rows of hand-soldered 1840s tin food cans stacked in a dark wooden ship hold, lantern light, close-up of rough lead solder seams, " + ERA, 12), "in")],
      camera="Yakın plan, itme", avatar="Yok", place="Erebus, kiler", light="Fener", mood="Uğursuz ipucu",
      sfx=["ship_creak", "hit_low"], music="tension_soft")
scene("S15", 3, "Gemilerde toplam yüz otuz dört kişi var. Rıhtımdaki kalabalığın içinde hiç kimse, bu adamların bir daha görülmeyeceğini düşünmüyor.",
      [("arc:crew_1845", "in"),
       (g("g13", f"two {SHIP}s with sails set leaving the river Thames estuary in 1845, small boats, waving crowd on the shore, morning light, wide shot, {ERA}", 23), "out")],
      camera="Geniş, geri çekilme", avatar="Kalabalıkta", place="Thames ağzı", light="Sabah", mood="Veda",
      sfx=["crowd_harbor", "gulls", "waves_mid"], music="theme_warm", transition="dip_black")

# ---------------------------------------------------------------- 4 GEMİDE YAŞAM
scene("S16", 4, "Orkney Adaları'nda son kez temiz su alınıyor. Otuz gün sonra Grönland kıyıları beliriyor.",
      [(g("g14", f"{AVATAR}, standing at the wooden rail of an 1840s ship, looking at giant icebergs and the mountainous coast of Greenland, grey sea, {STYLE}", 41), "in"),
       ("arc:erebus_terror_nz_1841", "left")],
      camera="Arkadan, küpeşte", avatar="Küpeştede, sırtı dönük", place="Davis Boğazı", light="Bulutlu", mood="Uzaklaşma",
      sfx=["waves_mid", "wind_mid", "ship_creak"], music="theme_sea")
scene("S17", 4, "Disko Körfezi'nde, ikmal gemisinden on öküz kesilip taze et olarak gemilere taşınıyor. Beş adam hastalık nedeniyle eve gönderiliyor. Geriye yüz yirmi dokuz kişi kalıyor.",
      [(g("g15", "1845 Disko Bay Greenland, two 1840s wooden naval ships and a supply ship anchored among small icebergs, rowing boats ferrying cargo, sailors in 1840s navy clothing, " + ERA + ", " + STYLE, 27), "right")],
      camera="Geniş", avatar="Yok", place="Disko Körfezi, Grönland", light="Kutup gündüzü", mood="Son temas",
      sfx=["waves_mid", "gulls", "oars"], music="theme_sea")
scene("S18", 4, "Denizciler burada ailelerine son mektuplarını yazıyor. Bu mektuplardan, Franklin'in gemide küfrü ve sarhoşluğu yasakladığını ve moralin yüksek olduğunu biliyoruz.",
      [(g("g16", "close-up of a sailor's hand writing a letter with a quill pen on paper by candle light below deck of an 1840s ship, ink pot, wooden table, " + ERA, 33), "in")],
      camera="Yakın plan", avatar="Yok", place="Güverte altı", light="Mum", mood="Duygusal",
      sfx=["quill", "ship_creak"], music="theme_soft")
scene("S19", 4, "Güverte altındayım. Yağ lambalarının isi, ıslak yün ve katran kokusu. Hamaklar sıra sıra. Burada yüz kişiden fazlası, bir koridordan daha dar bir dünyada yaşıyor.",
      [(g("g17", "first-person view walking through the cramped lower deck of an 1840s Royal Navy ship, rows of hanging hammocks, sailors resting, oil lamps, low wooden beams, " + ERA, 19), "in")],
      camera="POV, ileri yürüme", avatar="POV", place="Erebus, alt güverte", light="Loş lamba", mood="Klostrofobik",
      sfx=["ship_creak", "crew_murmur", "footsteps_wood"], music="theme_soft")
scene("S20", 4, "Temmuz sonunda, Baffin Körfezi'nde iki balina gemisi Erebus ve Terror'a rastlıyor. Gemiler, Lancaster Boğazı'na geçmek için buzun açılmasını bekliyor.",
      [(g("g18", f"two {SHIP}s moored to an ice floe in Baffin Bay, a whaling ship in the distance, calm water, low midnight sun, {STYLE}", 13), "left")],
      camera="Geniş", avatar="Yok", place="Baffin Körfezi", light="Gece yarısı güneşi", mood="Bekleyiş",
      sfx=["waves_soft", "ice_light"], music="theme_sea")
scene("S21", 4, "Bu, Avrupalıların onları son görüşü. Bundan sonrası için elimizde neredeyse hiçbir yazılı belge yok.",
      [(g("g19", f"two {SHIP}s sailing away into thick arctic fog, silhouettes fading, dark water, ominous, {STYLE}", 7), "out")],
      camera="Geri çekilme, sis", avatar="Yok", place="Lancaster Boğazı", light="Sis", mood="Kayboluş",
      sfx=["fog_horn_far", "wind_mid"], music="hit_low", transition="dip_black")
scene("S22", 4, "İlk kış Beechey Adası'nda geçiyor. Üç genç adam burada ölüyor: John Torrington, John Hartnell ve William Braine. Mezarları bugün hâlâ orada.",
      [(g("g20", "1846 winter camp on a barren snowy Arctic island, three wooden grave markers in the foreground, two frozen 1840s ships in the bay behind, dim polar light, " + STYLE, 25), "in"),
       ("arc:beechey_island", "right")],
      camera="Mezarlara itme", avatar="Yok", place="Beechey Adası", light="Kutup alacakaranlığı", mood="Yas",
      sfx=["wind_strong"], music="lament")
scene("S23", 4, "Yaklaşık yüz kırk yıl sonra bu mezarlar açıldığında, bilim insanları cesetlerde yüksek miktarda kurşun buldu. Kaynağı konservelerin lehimi miydi, yoksa geminin su sistemi mi? Kurşunun ölümlerdeki payı bugün hâlâ tartışılıyor.",
      [(g("g21", "macro close-up of an old corroded 1840s tin can with thick dripping lead solder seam, dark background, dramatic side light", 44), "in")],
      camera="Makro", avatar="Yok", place="Laboratuvar / canlandırma", light="Yan ışık", mood="Soru",
      sfx=["hit_low", "room_tone"], music="tension_soft")

# ---------------------------------------------------------------- 5 BUZ
scene("S24", 5, "Bin sekiz yüz kırk altı yazı. Gemiler güneye, Kral William Adası'na doğru ilerliyor. Franklin adanın batısından geçmeye karar veriyor.",
      [("arc:map_route", "drift"),
       (g("g22", f"two {SHIP}s sailing south through a narrow channel between broken sea ice floes, overcast summer arctic sky, aerial wide view, {STYLE}", 16), "in")],
      camera="Harita, sonra havadan geniş", avatar="Yok", place="Peel Boğazı", light="Bulutlu yaz", mood="Kararlılık",
      sfx=["waves_mid", "ice_light"], music="theme_sea")
scene("S25", 5, "Bugün biliyoruz ki bu yanlış taraftı. Adanın batısına kuzeyden sürekli kalın buz akıyor ve bu buz, kısa Arktik yazlarında bile çoğu zaman çözülmüyor. Yıllar sonra Amundsen, geçidi adanın doğusundan aşacaktı.",
      [(g("g23", "vast field of thick multi-year pack ice with pressure ridges stretching to the horizon, aerial view, grey sky, " + STYLE, 3), "right")],
      camera="Havadan pan", avatar="Yok", place="Victoria Boğazı", light="Gri", mood="Kaçınılmazlık",
      sfx=["wind_mid", "ice_creak"], music="tension_soft")
scene("S26", 5, "On iki Eylül bin sekiz yüz kırk altı. Buz gemilerin etrafında kapanıyor.",
      [("usr:u08", "in"), ("arc:musin_erebus_ice", "left")],
      camera="Tablolar", avatar="Yok", place="Kral William Adası kuzeybatısı", light="Fırtına", mood="Dram",
      sfx=["ice_crack", "wind_strong"], music="tension_hit")
scene("S27", 5, "Bu bir kilit değil, bir mengene. Buz gövdeyi sıkıştırdıkça ahşap inliyor. Geceleri bu sesler, geminin bir ucundan öbür ucuna yankılanıyor.",
      [("arc:terror_thrown_up", "in"),
       (g("g24", "inside the dark wooden hull of an 1840s ship, frost covering the beams and planks, a single oil lamp swinging, cracks in the planking, eerie, " + STYLE, 29), "drift")],
      camera="İç mekân, sallanan lamba", avatar="Yok", place="Terror, ambar", light="Tek lamba", mood="Korku",
      sfx=["ship_groan", "ice_crack"], music="tension_soft")
scene("S28", 5, "Ve kış geliyor. Güneş aylarca ufkun altında kalıyor. Sıcaklık eksi kırk dereceye kadar düşebiliyor.",
      [(g("g25", f"two {SHIP}s frozen in pack ice during polar night, green aurora borealis in the starry sky, faint lantern light in the stern windows, snow, {STYLE}", 51), "up"),
       ("usr:u03", "in")],
      camera="Gökyüzüne tilt", avatar="Yok", place="Victoria Boğazı", light="Kutup gecesi, aurora", mood="Yalnızlık",
      sfx=["wind_strong", "ice_creak"], music="drone_low")
scene("S29", 5, "Gemiler en yakın kıyıdan yaklaşık yirmi kilometre uzakta, buzun ortasında. Avlanacak hayvan neredeyse yok. Adamlar neredeyse tamamen ambardaki erzağa mahkûm.",
      [(g("g26", f"{AVATAR}, standing alone on the frozen sea between two ice-bound ships under a dark polar sky, endless white ice to the horizon, tiny figure, {STYLE}", 37), "out")],
      camera="Geniş, geri çekilme", avatar="Küçük figür, sırtı dönük", place="Buz", light="Karanlık", mood="Tecrit",
      sfx=["wind_strong"], music="drone_low", transition="dip_black")

# ---------------------------------------------------------------- 6 HAYATTA KALMA
scene("S30", 6, "Bin sekiz yüz kırk yedi baharı. Teğmen Graham Gore liderliğinde sekiz kişilik bir ekip kızaklarla adaya çıkıyor ve bir taş yığınının içine bir not bırakıyor.",
      [("arc:gore", "in"),
       (g("g27", "small party of 1840s British naval sailors in heavy wool coats hauling a wooden sledge across snow toward a stone cairn on a low gravel shore, overcast, " + ERA + ", " + STYLE, 61), "left")],
      camera="Portre, sonra geniş", avatar="Uzakta, gözlemci", place="Kral William Adası", light="Bulutlu", mood="Umut",
      sfx=["wind_mid", "sledge", "footsteps_snow"], music="theme_soft")
scene("S31", 6, "Not yirmi sekiz Mayıs tarihli. İçinde küçük bir hata bile var: Beechey Adası'ndaki kışın yılı yanlış yazılmış. Ve not, iki kelimeyle bitiyor: Her şey yolunda.",
      [("arc:victory_point_note", "in")],
      camera="Belgeye itme", avatar="Yok", place="Arşiv", light="Arşiv", mood="İroni", sfx=["paper"], music="silence_hit")
scene("S32", 6, "Yaklaşık iki hafta sonra, on bir Haziran bin sekiz yüz kırk yedide, Sir John Franklin ölüyor. Neden öldüğünü bilmiyoruz. Mezarı bugüne kadar bulunamadı.",
      [(g("g28", "empty captain's cabin of an 1840s ship, an empty wooden chair at a desk with charts and a cocked hat, a candle just extinguished with a wisp of smoke, cold blue light from the window, " + ERA, 15), "in"),
       ("arc:franklin_1845_dag", "out")],
      camera="Boş sandalyeye itme", avatar="Yok", place="Erebus, kaptan kamarası", light="Sönmüş mum", mood="Kayıp",
      sfx=["room_tone", "bell_toll"], music="lament")
scene("S33", 6, "Komuta artık Francis Crozier'de. Yaz geliyor, ama buz çözülmüyor. Gemiler ikinci bir kışa hapsoluyor.",
      [("arc:crozier", "in"),
       (g("g29", f"two {SHIP}s still trapped in ice in summer, meltwater pools on the ice, grey fog, sailors standing on deck looking out, {STYLE}", 38), "right")],
      camera="Portre, sonra geniş", avatar="Yok", place="Victoria Boğazı", light="Sisli yaz", mood="Umutsuzluk",
      sfx=["wind_mid", "ice_creak"], music="tension_soft")
scene("S34", 6, "Sonraki aylarda tam olarak ne yaşandığını bilmiyoruz. Sadece sonuçlarını biliyoruz. Adamlar ölmeye başlıyor. İskorbüt, belki tüberküloz, belki kurşun. Araştırmacılar, taze yiyecekten yoksun bu beslenmenin C vitamininin yanında B1 vitamini eksikliğine de yol açmış olabileceğini düşünüyor.",
      [(g("g30", "dim sick bay below deck of an 1840s ship, pale exhausted sailors lying in hammocks under wool blankets, a surgeon with a lantern, somber, no gore, " + ERA, 47), "drift")],
      camera="Yavaş kayma", avatar="Yok", place="Revir", light="Fener", mood="Kasvet",
      sfx=["ship_creak", "cough_far", "wind_soft"], music="lament")
scene("S35", 6, "Gece güvertedeyim. Kimse yüksek sesle söylemiyor ama sessizlik bir şey anlatıyor: Buz onları bırakmazsa, onlar gemileri bırakmak zorunda kalacak.",
      [(g("g31", f"{AVATAR}, standing on the snow-covered deck of an 1840s ship at night among frozen ropes and rigging, lantern light, looking out at dark ice, {STYLE}", 53), "in")],
      camera="Arkadan, gece güvertesi", avatar="Sırtı dönük, küpeştede", place="Erebus güvertesi", light="Fener, gece", mood="Karar",
      sfx=["wind_strong", "rope_creak"], music="drone_rise", transition="dip_black")

# ---------------------------------------------------------------- 7 TERK
scene("S36", 7, "Yirmi iki Nisan bin sekiz yüz kırk sekiz. Karar verildi. Erebus ve Terror terk ediliyor.",
      [(g("g32", f"long line of 1840s British sailors in heavy coats leaving two ice-bound ships, hauling wooden boats mounted on sledges across the snow, blizzard, wide shot, {ERA}, {STYLE}", 71), "left"),
       ("usr:u07", "right")],
      camera="Geniş, yan kaydırma", avatar="Kenarda izliyor", place="Victoria Boğazı", light="Tipi", mood="Ağır",
      sfx=["wind_strong", "sledge", "footsteps_snow"], music="march")
scene("S37", 7, "Üç gün sonra, Victory Point'te o eski notu çıkarıyorlar ve kâğıdın kenarlarına yeni satırlar ekliyorlar. Bu, seferden bize kalan son yazılı belge.",
      [(g("g33", "first-person view, gloved hands opening a small tin canister found inside a stone cairn, a folded paper document inside, snow, 1840s, " + STYLE, 22), "in"),
       ("arc:victory_point_note", "up")],
      camera="POV, sonra belge", avatar="Eller", place="Victory Point", light="Gri", mood="Gerilim",
      sfx=["metal_tin", "paper", "wind_mid"], music="tension_soft")
scene("S38", 7, "Notta şunlar yazıyor: Franklin on bir Haziran'da öldü. O güne kadar dokuz subay ve on beş denizci hayatını kaybetti. Kaptan Crozier komutasındaki yüz beş kişi, yarın, yirmi altı Nisan'da, Back Nehri'ne doğru yola çıkıyor.",
      [("arc:victory_point_note", "down")],
      camera="Belge üzerinde satır satır", avatar="Yok", place="Arşiv", light="Arşiv", mood="Ağırlık",
      sfx=["paper", "room_tone"], music="lament")
scene("S39", 7, "Back Nehri yüzlerce kilometre güneyde. Oraya varsalar bile, en yakın karakola ulaşmak için haftalarca, belki aylarca yol gerekiyor.",
      [(g("g34", "vast empty snowy arctic landscape stretching to the horizon, a faint frozen river in the far distance, low sun, overwhelming scale, " + STYLE, 18), "out")],
      camera="Geniş, geri çekilme", avatar="Yok", place="Adelaide Yarımadası yönü", light="Alçak güneş", mood="Umutsuz mesafe",
      sfx=["wind_strong"], music="drone_low")
scene("S40", 7, "Ve yanlarında götürdüklerine bakın: Kızaklara bağlı ağır filikalar. İçlerinde gümüş çatal bıçaklar, kitaplar, sabunlar, terlikler. On bir yıl sonra bulunan bir filikada, bu eşyaların yanında iki iskelet vardı.",
      [(g("g35", "an abandoned heavy wooden ship's boat mounted on a sledge half-buried in snow on a barren shore, scattered silver cutlery, old books, a pair of slippers in the snow, overcast, 1840s, " + STYLE, 35), "in")],
      camera="Nesnelere itme", avatar="Yok", place="Erebus Koyu", light="Bulutlu", mood="Trajedi",
      sfx=["wind_mid", "hit_low"], music="lament")
scene("S41", 7, "Bu adamlar denizciydi. Karada yüzlerce kilometre yürümek için eğitilmemişlerdi. Yine de yürüdüler.",
      [(g("g36", "line of exhausted 1840s sailors walking in single file across a snowy plain toward the horizon, seen from behind, low sun, long shadows, " + ERA + ", " + STYLE, 59), "left")],
      camera="Arkadan, geniş", avatar="Yok", place="Kral William Adası", light="Alçak güneş", mood="Onur, hüzün",
      sfx=["footsteps_snow", "wind_mid"], music="march", transition="dip_black")

# ---------------------------------------------------------------- 8 İZİNDE
scene("S42", 8, "Ben de onların izini takip ediyorum. Kral William Adası'nın batı kıyısı boyunca, güneye.",
      [(g("g37", f"{AVATAR}, walking away along a desolate snowy gravel coastline following old boot tracks, overcast, wide shot, {STYLE}", 64), "in")],
      camera="Arkadan takip", avatar="Sırtı dönük, yürüyor", place="Kral William Adası batı kıyısı", light="Bulutlu", mood="Arayış",
      sfx=["footsteps_snow", "wind_mid"], music="theme_soft")
scene("S43", 8, "İngiltere'de ise iki yıl boyunca hiçbir haber gelmiyor. Lady Jane Franklin; Amiralliği, gazeteleri, bütün ülkeyi harekete geçiriyor.",
      [("arc:lady_jane", "in"),
       (g("g38", "1840s London street, Victorian newsboys and crowd reading newspapers about the missing Arctic expedition, gas lamps, rain, " + ERA, 48), "right")],
      camera="Portre, sonra sokak", avatar="Yok", place="Londra", light="Yağmurlu gün", mood="Endişe",
      sfx=["rain_city", "crowd_far"], music="theme_warm")
scene("S44", 8, "Bin sekiz yüz kırk sekizden sonra Arktik'e onlarca arama seferi gönderiliyor. Ödül ilanları basılıyor. Kuzeybatı Geçidi'ni arayan gemiler, bu kez Franklin'i arıyor.",
      [("arc:reward_poster", "down"), ("arc:arctic_council", "left")],
      camera="Belgeler", avatar="Yok", place="Arşiv", light="Arşiv", mood="Arayış", sfx=["paper"], music="theme_warm")
scene("S45", 8, "Bin sekiz yüz elli dörtte İskoç kâşif John Rae, Pelly Körfezi'nde İnuit avcılarla karşılaşıyor. Anlattıkları korkunç: Otuz beş, kırk kadar beyaz adam, büyük bir nehrin ağzına yakın bir yerde açlıktan ölmüş.",
      [("arc:john_rae", "in"),
       (g("g39", "1850s Arctic, a European explorer in fur clothing listening to Inuit hunters in traditional caribou-skin parkas beside a snow igloo, respectful, documentary realism, " + STYLE, 66), "left")],
      camera="Portre, sonra canlandırma", avatar="Yok", place="Pelly Körfezi", light="Bahar ışığı", mood="Şok",
      sfx=["wind_soft"], music="tension_soft")
scene("S46", 8, "İnuit, Rae'ye seferden kalan eşyaları gösteriyor: Franklin'in, Crozier'in, Fitzjames'in izlerini taşıyan gümüş çatal ve kaşıklar. Ve son bir ayrıntı: Bazı adamların hayatta kalmak için ölen arkadaşlarının bedenlerine başvurduğunu.",
      [(g("g40", "Victorian silver forks and spoons with engraved family crests laid out on a caribou fur, close-up, natural light, museum realism", 72), "in")],
      camera="Makro", avatar="Yok", place="Canlandırma", light="Doğal", mood="Karanlık gerçek",
      sfx=["hit_low", "room_tone"], music="tension_soft")
scene("S47", 8, "Victoria dönemi İngiltere'si bu habere öfkeyle tepki veriyor. Rae suçlanıyor. Lady Franklin'in yanında yer alan romancı Charles Dickens bile, İnuit'e güvenilemeyeceğini yazıyor. Ama yüz yılı aşkın süre sonra yapılan kemik analizleri, İnuit'in doğruyu söylediğini gösterdi.",
      [("arc:man_proposes", "right")],
      camera="Tablo üzerinde pan", avatar="Yok", place="Arşiv", light="Arşiv", mood="Adalet", sfx=["room_tone"], music="lament")
scene("S48", 8, "Bin sekiz yüz elli dokuz. Lady Franklin'in desteklediği Fox seferinden Teğmen William Hobson, Victory Point'teki taş yığınını buluyor. Ve içindeki notu.",
      [("usr:u06", "in"), ("arc:victory_point_note", "in")],
      camera="Gravür, belge", avatar="Yok", place="Victory Point", light="Arşiv", mood="Keşif",
      sfx=["wind_mid", "paper"], music="theme_soft")
scene("S49", 8, "On bir yıl sonra ilk kez, dünya gemilerin terk edildiğini ve Franklin'in öldüğünü öğreniyor.",
      [(g("g41", f"{AVATAR}, standing beside a tall stone cairn on a snowy windswept point overlooking frozen sea, dusk, {STYLE}", 81), "out")],
      camera="Geniş, arkadan", avatar="Taş yığınının yanında", place="Victory Point", light="Alacakaranlık", mood="Hüzün",
      sfx=["wind_strong"], music="lament")
scene("S50", 8, "İzler güneye, Adelaide Yarımadası'na kadar uzanıyor. Bugün Starvation Cove, yani Açlık Koyu olarak bilinen yere kadar. Bazı adamlar Simpson Boğazı'nı geçip anakaraya ulaştı. Ama Back Nehri'ne kimse varamadı. Adanın güney kıyısında, McClintock'un ekibi yüzüstü yatan bir iskelet buldu. Üzerindeki kâğıtlar Terror'dan Harry Peglar adlı bir denizciye aitti. Yüz altmış yedi yıl sonra, iki bin yirmi altıda yapılan DNA testi, bu adamın gerçekten Peglar olduğunu doğruladı.",
      [(g("g42", "desolate shallow arctic cove with low barren gravel shore, scattered weathered wooden debris, grey sky, melancholic, wide, " + STYLE, 77), "right")],
      camera="Geniş pan", avatar="Yok", place="Starvation Cove", light="Gri", mood="Son",
      sfx=["wind_mid", "waves_soft"], music="lament")
scene("S51", 8, "Crozier'e ne oldu? Son hayatta kalan kimdi? Bazı İnuit anlatıları, küçük grupların bir süre daha yaşamış olabileceğini düşündürüyor. Bunu kesin olarak bilmiyoruz. Belki hiçbir zaman bilemeyeceğiz.",
      [(g("g43", "a single distant human figure in an 1840s naval greatcoat walking away into a white blizzard, barely visible, vast emptiness, " + STYLE, 88), "in")],
      camera="Uzak figüre itme", avatar="Yok", place="Bilinmeyen", light="Tipi", mood="Gizem",
      sfx=["wind_strong"], music="drone_low", transition="dip_black")

# ---------------------------------------------------------------- 9 ENKAZLAR
scene("S52", 9, "Ama hikâyenin bir parçası, denizin altında bekliyordu.",
      [(g("g44", "underwater view looking up at the surface of a cold arctic sea, light rays through the water, floating ice above, blue-green, " + STYLE, 91), "down")],
      camera="Su altına dalış", avatar="Yok", place="Kraliçe Maud Körfezi", light="Su altı ışınları", mood="Geçiş",
      sfx=["splash", "underwater"], music="theme_deep")
scene("S53", 9, "İnuit anlatıları yıllardır Adelaide Yarımadası açıklarında batan bir gemiden söz ediyordu. Gjoa Haven'lı İnuk tarihçi Louie Kamookak gibi isimler, bu hikâyeleri aramalara taşıdı.",
      [("arc:erebus_model_ice", "in"), ("arc:inuit_guardians", "right")],
      camera="Maket, insanlar", avatar="Yok", place="Gjoa Haven", light="Doğal", mood="Saygı",
      sfx=["room_tone", "wind_soft"], music="theme_deep")
scene("S54", 9, "Eylül iki bin on dört. Arama, birkaç gün önce Hat Adası'nda bulunan bir donanma parçasıyla daralmıştı. Ve Parks Canada liderliğindeki ekip, Wilmot ve Crampton Körfezi'nde, yalnızca on bir metre derinlikte bir enkaz buldu. Erebus.",
      [("usr:u02", "in"), ("usr:u05", "left")],
      camera="Su altı", avatar="Yok", place="Wilmot ve Crampton Körfezi", light="Su altı", mood="Zafer, huşu",
      sfx=["underwater", "bubbles", "hit_low"], music="reveal")
scene("S55", 9, "Gemi şaşırtıcı derecede sağlamdı. Güverte kalasları, toplar ve geminin çanı. O çan, bugün yeniden su yüzünde.",
      [("usr:u14", "drift"), ("arc:erebus_bell", "in")],
      camera="Su altı, sonra çan", avatar="Yok", place="Erebus enkazı", light="Su altı / müze", mood="Huşu",
      sfx=["underwater", "bell_soft"], music="reveal")
scene("S56", 9, "İki yıl sonra sıra Terror'daydı. Arama gemisindeki İnuk avcı Sammy Kogvik, yıllar önce buzun içinden yükselen bir direk gördüğünü anlattı. Ekip, onun anlattıklarına güvendi ve rotasını Terror Körfezi'ne çevirdi.",
      [(g("g45", "small modern research vessel sailing into a calm arctic bay surrounded by low barren hills, present day, overcast, " + STYLE, 95), "left")],
      camera="Geniş", avatar="Yok", place="Terror Körfezi, 2016", light="Bulutlu", mood="İpucu",
      sfx=["waves_soft", "engine_boat"], music="theme_deep")
scene("S57", 9, "İki buçuk saat sonra, yirmi dört metre derinlikte, Terror bulundu. Ambar kapakları kapalı, pencere camları yerinde. Neredeyse terk edildiği gün gibi.",
      [(g("g46", "underwater wreck of a 19th century wooden sailing ship resting upright on the seabed in cold green water, intact deck, stern windows, covered in kelp and sea anemones, divers lights, " + STYLE, 99), "in"),
       ("usr:u15", "right")],
      camera="Su altı, itme", avatar="Yok", place="Terror enkazı", light="Dalgıç ışıkları", mood="Huşu",
      sfx=["underwater", "bubbles"], music="reveal")
scene("S58", 9, "Ve yeni bir soru doğdu. Erebus, terk edildiği yerin çok daha güneyinde bulundu. Bazı araştırmacılar, adamların bir kısmının gemiye geri dönmüş olabileceğini düşünüyor. Bu henüz kanıtlanmış değil.",
      [("arc:map_route", "drift"), (g("g47", f"a lone {SHIP} drifting south through broken sea ice with a few figures on deck, dusk, mysterious, {STYLE}", 102), "right")],
      camera="Harita, canlandırma", avatar="Yok", place="Kraliçe Maud Körfezi", light="Alacakaranlık", mood="Gizem",
      sfx=["ice_light", "wind_mid"], music="tension_soft")
scene("S59", 9, "Bugün iki enkaz da Kanada'nın ve İnuit'in ortak mirası. Alanı Gjoa Haven'lı İnuit koruyucular gözetliyor. Dalgıçlar her yıl yeni eserler çıkarıyor. DNA analizleri de mürettebattan birkaç kişiye isimlerini geri verdi. İki bin yirmi dörtte bunlardan biri, Kaptan James Fitzjames oldu.",
      [("arc:terror_plate", "in"), ("arc:erebus_barge_2019", "left"), ("arc:fitzjames", "in")],
      camera="Eserler, insanlar, portre", avatar="Yok", place="Günümüz", light="Doğal", mood="Kapanış",
      sfx=["room_tone", "waves_soft"], music="theme_deep", transition="dip_black")

# ---------------------------------------------------------------- 10 FİNAL
scene("S60", 10, "Saati yeniden çeviriyorum. Buz, kızaklar, mektuplar. Hepsi geride kalıyor.",
      [("gen:g07", "out")],
      camera="POV saat", avatar="Eller", place="Zaman geçişi", light="Mavi parlama", mood="Dönüş",
      sfx=["clock_tick", "whoosh_big"], music="rise_hit", transition="flash_white")
scene("S61", 10, "Franklin seferi bir başarısızlık hikâyesi olarak anılıyor. Ama belki asıl ders başka. En gelişmiş teknoloji, en sağlam gemiler, üç yıllık erzak. Hiçbiri, o toprakları tanıyanları dinlemenin yerini tutmadı.",
      [(g("g48", f"{AVATAR}, standing on a hill at sunset looking over a calm arctic sea with drifting ice, present day, warm low light mixed with cold blue, {STYLE}", 105), "in")],
      camera="Arkadan, gün batımı", avatar="Tepede, sırtı dönük", place="Kral William Adası, günümüz", light="Gün batımı", mood="Tefekkür",
      sfx=["wind_soft", "waves_soft"], music="finale")
scene("S62", 10, "Yüz altmış yıl boyunca cevabın bir kısmı İnuit'in hikâyelerindeydi. Sadece birinin dinlemesini bekliyordu.",
      [("arc:inuit_guardians", "in")],
      camera="Yavaş itme", avatar="Yok", place="Gjoa Haven", light="Doğal", mood="Saygı", sfx=["wind_soft"], music="finale")
scene("S63", 10, "Ve hâlâ cevapsız sorular var. Belki gemilerin içinde, çamurun altında, seferin kayıp kayıtları duruyor. Belki bir gün, o yüz yirmi dokuz kişinin son günlerini kendi kelimeleriyle okuyacağız.",
      [(g("g49", "underwater inside a 19th century shipwreck cabin, silt-covered wooden drawers and a desk, a diver's torch beam revealing shapes in the darkness, mysterious, " + STYLE, 109), "in")],
      camera="Su altı, karanlık", avatar="Yok", place="Erebus içi (canlandırma)", light="El feneri", mood="Umut, gizem",
      sfx=["underwater"], music="finale")
scene("S64", 10, "Ben bir zaman yolcusuyum. Bir sonraki yolculukta sizi başka bir gizemin içine götüreceğim. Bir Garip Tarih'e hoş geldiniz.",
      [(g("g50", f"{AVATAR}, walking away across snowy sea ice toward a glowing horizon under a starry sky with faint aurora, wide, {STYLE}", 113), "in"),
       ("usr:u01", "in")],
      camera="Arkadan, uzaklaşma", avatar="Uzaklaşan figür", place="Buz", light="Yıldızlı gece, ufuk ışığı", mood="Kapanış",
      sfx=["wind_soft", "footsteps_snow"], music="finale", transition="fade_out")


def tts_text(text: str) -> str:
    for k in sorted(PHONETIC, key=len, reverse=True):
        text = text.replace(k, PHONETIC[k])
    return text


def build() -> None:
    out_scenes = []
    for s in SCENES:
        shots = []
        for src, move in s["shots"]:
            kind, name = src.split(":", 1)
            if kind == "gen":
                shots.append(dict(source="generated", id=name, label=L_GEN, move=move,
                                  image_prompt=GEN[name]["prompt"], seed=GEN[name]["seed"],
                                  video_prompt=GEN[name]["video_prompt"], file=f"assets/generated/{name}.png"))
            else:
                folder = "archive" if kind == "arc" else "user"
                shots.append(dict(source=folder, id=name, label=ARC[name], move=move, file=f"assets/{folder}/{name}"))
        d = {k: v for k, v in s.items() if k != "shots"}
        d["tts_text"] = tts_text(s["narration"])
        d["shots"] = shots
        out_scenes.append(d)
    for i, d in enumerate(out_scenes):
        d["prev"] = out_scenes[i - 1]["id"] if i else None
        d["next"] = out_scenes[i + 1]["id"] if i + 1 < len(out_scenes) else None
    (EP / "scenes.json").write_text(json.dumps({"episode": "franklin_expedition_1845", "scenes": out_scenes,
                                                "generated_images": GEN}, ensure_ascii=False, indent=1))
    lines = ["# Senaryo — Franklin Keşif Seferi (1845)", "", "*Bir Garip Tarih* · Anlatıcı: anonim zaman yolcusu · Dil: Türkçe", ""]
    ch = 0
    words = 0
    for d in out_scenes:
        if d["chapter"] != ch:
            ch = d["chapter"]
            lines += [f"## BÖLÜM {ch} — {d['chapter_title']}", ""]
        lines += [f"**{d['id']}** — *{d['place']}* · {d['camera']}", "", d["narration"], ""]
        words += len(d["narration"].split())
    lines.insert(3, f"Kelime sayısı: {words}")
    (EP / "script.md").write_text("\n".join(lines))
    print(len(out_scenes), "scenes,", words, "words,", len(GEN), "generated images")


if __name__ == "__main__":
    build()
