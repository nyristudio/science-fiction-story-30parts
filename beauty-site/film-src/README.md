# Filmin kaynakları

Sahneler Blender'ın Python modülüyle kurulur, ışık hesabı Cycles ile yapılır. Ekran kartı gerekmez; dört çekirdekli bir bilgisayarda kare başına yaklaşık 30-90 saniye sürer.

```bash
python3.13 -m venv venv && . venv/bin/activate
pip install bpy==5.3.1 numpy scipy opencv-python-headless pillow OpenEXR
python bake_trav.py      # traverten dokusu
python silk_sim.py       # ipek örtünün hareketi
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
python shoot.py drop p 9-44 1 26          # hızlı anlar daha sık karelenir
python shoot.py hall p 0-64:4 1 20        # yavaş kamera: seyrek kare yeter
python encode.py p -v                      # renk, WebP, hareket haritaları -> ../film
python mids.py p drop out/ara.png          # en zayıf ara kareleri gösterir
python scene_cinema.py p .75 32 all        # sinema salonunun katmanları
python cinema_out.py p out/onizleme.png export
python score.py                            # müzik ve efektler -> ../film/audio
```

Ara kareler tahmin edilmez: `geo.py` her kare çifti için sahneye ışın gönderir, çarptığı noktanın iki karede nerede durduğunu ve görünüp görünmediğini hesaplar. Sayfadaki oynatıcı bu haritayla iki kareyi birleştirir.

Renk ayarı `encode.py` içindeki `LOOK`, kamera yolları sahne dosyalarındaki `KEYS` / `pose` bölümündedir.
