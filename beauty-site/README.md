# Maison Lumière: içine girilen bir film

Bir güzellik evi için tek sayfalık, derleme gerektirmeyen statik site. Ziyaretçi önce küçük bir sinema salonunda oturur; salon ışıkları söner, perdede film başlar. Sayfayı kaydırdıkça kamera koltukların üzerinden perdeye ilerler ve filmin içine girer: serum damlası düşer, ipek örtü açılır, traverten spa salonunda yürünür, kubbeden ışığa çıkılır. Ardından bakımlar, ziyaret, üyelik, bilet biçiminde randevu ve jenerik gelir.

## Yerelde açma
Film kareleri `file://` üzerinden yüklenmez. Klasörde `python3 -m http.server` çalıştırıp `http://localhost:8000` adresini açın. GitHub Pages, Netlify gibi her statik barındırmada olduğu gibi çalışır.

## Dosyalar
| Yol | İçerik |
|---|---|
| `index.html`, `style.css` | Bölümler ve görünüm (siyah, şampanya altını, fildişi; Cormorant Garamond + Inter) |
| `film.js` | Film oynatıcısı ve sinema salonu |
| `main.js` | Menü, sayfa geçişleri, bakım kartları, bilet, jenerik |
| `film/p`, `film/l` | Telefon (720×1280) ve geniş ekran (1440×602) film kareleri, WebP |
| `film/p.json`, `film/l.json`, `*-flow.webp` | Kare listesi ve kareler arası hareket haritaları |
| `film/room` | Sinema salonu; duvar ve üç koltuk sırası ayrı katmanlar |
| `film/audio` | Müzik ve dört efekt |
| `film-src` | Filmin kaynakları (Blender sahneleri, renk, müzik) |
| `assets` | Bakım fotoğrafları (Higgsfield görselleri) ve yedek açılış görseli |

## Film nasıl çalışır
- Kareler gerçek ışık hesabıyla (Blender Cycles) üretildi. Oynatıcı komşu iki kareyi hareket haritasına göre birleştirir; bu yüzden görüntü her kaydırma hızında akıcıdır.
- Kurgu `film.js` başındaki `EDIT` listesidir: sahne, ilk kare, son kare, kaç ekran boyu kaydırma, oynatılınca kaç saniye.
- Filmin üzerindeki yazılar `index.html` içinde `data-in` / `data-out` ile kare numarasına bağlıdır (`drop:19`, `hall:46` gibi). Geniş ekranda başka bir an gerekiyorsa `data-in-l` / `data-out-l` yazılır.
- Ekran dikse `film/p`, genişse `film/l` yüklenir. `film/l` bulunamazsa dik film gösterilir.
- Ses kapalı başlar; "Filmi sesli oynat" ya da hoparlör düğmesiyle açılır.
- Cihazda "hareketi azalt" açıksa kamera yolculuğu yerine sade geçiş yapılır. WebGL yoksa kareler doğrudan çizilir; kareler yüklenemezse sabit görsel gösterilir.

## Yayına almadan önce
Şunlar örnektir, kendi bilgilerinizle değiştirin: marka adı, adres, telefon, çalışma saatleri, fiyatlar, seans süreleri ve akışları, üyelik içerikleri.

Randevu formu bilgileri kontrol eder ve bileti hazırlar, ama **hiçbir yere göndermez**. Gerçek randevu için `main.js` içindeki `submit` bölümüne bir form servisi ya da kendi sunucunuz bağlanmalıdır.
