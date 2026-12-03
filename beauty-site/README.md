# Maison Lumière — Lüks Güzellik Merkezi Sitesi

Statik, derleme gerektirmeyen tek sayfa site. `index.html` dosyasını tarayıcıda açmanız yeterli.

## Yapı
- `index.html` — içerik ve bölümler (Hero, Hizmetler, Deneyim, Ritüel, Üyelik, Yorumlar, Randevu)
- `style.css` — tasarım sistemi (siyah / şampanya altını, Cormorant Garamond + Inter), responsive ve `prefers-reduced-motion` desteği
- `main.js` — Three.js (r128) ile gerçek zamanlı 3D sahneler ve UI etkileşimleri
- `journey.js` — kaydırmaya bağlı 3D yolculuk: kamera üç altın kemerden geçer, Higgsfield serum görselinden dekupe edilmiş gerçek şişe tablodan kopup eşlik eder, sonda kubbeli rotundada tavandaki görsele yükselir

## 3D & Animasyon
- **Hero:** shader ile sıvı altın küre, dönen ince halkalar, yörüngedeki inciler, altın toz parçacıkları; fare ve scroll ile parallax
- **Deneyim:** sürüklenerek döndürülebilen 3D altın küre (ataletli), kaide ve torus-knot hale
- 3D tilt + parlama efektli hizmet kartları, manyetik butonlar, özel imleç, scroll reveal, sayaçlar, yorum slaytı

## Yerelde açma
3D dokular `file://` ile yüklenmez; klasörde `python3 -m http.server` çalıştırıp `http://localhost:8000` adresinden açın (GitHub Pages, Netlify vb. sorunsuz çalışır).

## Görseller
Hero ve hizmet kartı görselleri Higgsfield (GPT Image 2.6) ile üretildi ve `assets/` klasöründe WebP olarak duruyor.

**Hero videosu:** Higgsfield'da üreteceğiniz videoyu `assets/hero.mp4` adıyla kaydedin; sayfa onu otomatik olarak arka planda (sessiz, döngüde) oynatır. Dosya yoksa 3D sahne tek başına çalışır.

## Notlar
- Randevu formu şu an istemci tarafında doğrulama yapar; gerçek gönderim için bir backend/form servisi bağlanmalıdır.
- Adres, telefon ve fiyatlar örnek verilerdir.

## Higgsfield video promptları (ücretsiz hak: Claude chat / Cowork üzerinden)
Hepsi **Seedance 2.5**, `omni_reference`, 6 sn, 720p, sessiz. Başlangıç görseli olarak belirtilen iş (job) ID'sini kullanın.

| Dosya | Oran | Başlangıç görseli | Prompt |
|---|---|---|---|
| `assets/hero.mp4` | 16:9 | `3766311c-2c03-4c1e-a8fd-d61b23a87a65` | Seamless luxury 3D loop: the champagne-gold liquid sphere slowly rotates and ripples like molten metal above the black marble pedestal, rose-gold silk ribbons gently swirl around it, pearls drift in slow orbit, tiny gold dust particles float upward, soft caustic light shimmers, very slow cinematic camera push-in, elegant and calm, no text, no people |
| `assets/serum.mp4` | 3:4 | `95097dbc-32ac-4ff2-9323-4edb23d12b9c` | Luxury 3D product loop: a single golden drop falls from the gold dropper into the frosted serum bottle, the liquid gold pool beneath gently ripples, satin rose petals sway softly, warm champagne reflections glide across the glass, slow orbiting camera, premium skincare commercial, no text, no logo |
| `assets/gua-sha.mp4` | 3:4 | `9231611d-d6e4-4216-9794-1ce6d0ee6bff` | Luxury 3D loop: the jade roller slowly rolls and the gold gua sha stone gently tilts, water droplets glisten and slide down the stone, soft mist drifts through the frame, ivory silk ribbons flow in slow motion, calm spa atmosphere, slow camera drift, no text, no people |
| `assets/spa.mp4` | 3:4 | `d80ee797-81ef-493d-b44d-5b2b27379edf` | Luxury spa interior cinemagraph: warm hidden gold light gently breathes in the travertine arch, thin steam rises softly, the orchid petals sway slightly, dust particles float in volumetric light beams, very slow camera push-in, serene quiet luxury, no text, no people |

Video dosyalarını bu adlarla `assets/` klasörüne koymanız yeterli: hero videosu arka planda döngüde oynar, kart videoları masaüstünde fareyle üzerine gelince, mobilde kart ekrandayken oynar. Video yoksa görsel gösterilir.
