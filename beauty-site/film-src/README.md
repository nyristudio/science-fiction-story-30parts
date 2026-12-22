# Filmin kaynakları

Sahneler Blender'ın Python modülüyle kurulur, ışık hesabı Cycles ile yapılır. Ekran kartı gerekmez; dört çekirdekli bir bilgisayarda kare başına yaklaşık 30-90 saniye sürer.

```bash
python3.13 -m venv venv && . venv/bin/activate
pip install bpy==5.3.1 numpy scipy opencv-python-headless pillow OpenEXR
python bake_trav.py      # traverten dokusu
python silk_sim.py 150   # ipek örtünün hareketi
```

## Kareleri üretmek
`python shoot.py <sahne> <p|l> <kareler> 1 <örnek>`: `p` telefon, `l` geniş ekran.

| Sahne | Kareler | İçerik |
|---|---|---|
| `drop` | 0-80 | Damla, düşüş, sıçrama, şişe |
| `ritual` | 0-48 | İpek örtü, gua sha ve rulo |
| `hall` | 0-64 | Traverten salon, spa yatağı, kubbe |

```bash
python shoot.py drop p 0-80:2 1 26
python shoot.py drop p 7-56 1 26          # hızlı anlar daha sık karelenir
# kopma, suya değme ve sıçrama için yarım ve çeyrek kareler
python shoot.py drop p 9.25,9.5,9.75,10.25,10.5,11.5,12.5,13.5,14.5,15.5,15.75,16.25,16.5,16.75,17.25,17.5,17.75,18.5,19.5,20.5,21.5,22.5,23.5,39.5,76.5,77.5,78.5,79.5 1 26
python shoot.py ritual p 0-34 1 24        # örtü çekilirken her kare
python shoot.py ritual p 9.5,10.5,11.5 1 24   # çok hızlı anlara yarım kareler (22.5'e kadar)
python shoot.py ritual p 34-48:2 1 24
python shoot.py hall p 0-64:4 1 20        # yavaş kamera: seyrek kare yeter
python encode.py p -v                      # renk, WebP, hareket haritaları -> ../film
python mids.py p drop out/ara.png          # en zayıf ara kareleri gösterir
python scene_cinema.py p .75 32 all        # sinema salonunun katmanları
python cinema_out.py p out/onizleme.png export
python score.py                            # müzik ve efektler -> ../film/audio
```

Ara kareler tahmin edilmez: `geo.py` her kare çifti için sahneye ışın gönderir, çarptığı noktanın iki karede nerede durduğunu ve görünüp görünmediğini hesaplar. Sayfadaki oynatıcı bu haritayla iki kareyi birleştirir.

Damla sahnesinde sıvı ayrı bir katmandır (`liquid.py`, `geo_drop.py`): damla, sıçrama ve kopan damlacık kendi dış çizgileri boyunca izlenir, arkalarındaki görüntü kendi hareketini korur.

Renk ayarı `encode.py` içindeki `LOOK`, kamera yolları sahne dosyalarındaki `KEYS` / `pose` bölümündedir.
