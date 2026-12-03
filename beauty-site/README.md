# Maison Lumière — Lüks Güzellik Merkezi Sitesi

Statik, derleme gerektirmeyen tek sayfa site. `index.html` dosyasını tarayıcıda açmanız yeterli.

## Yapı
- `index.html` — içerik ve bölümler (Hero, Hizmetler, Deneyim, Ritüel, Üyelik, Yorumlar, Randevu)
- `style.css` — tasarım sistemi (siyah / şampanya altını, Cormorant Garamond + Inter), responsive ve `prefers-reduced-motion` desteği
- `main.js` — Three.js (r128) ile gerçek zamanlı 3D sahneler ve UI etkileşimleri

## 3D & Animasyon
- **Hero:** shader ile sıvı altın küre, dönen ince halkalar, yörüngedeki inciler, altın toz parçacıkları; fare ve scroll ile parallax
- **Deneyim:** sürüklenerek döndürülebilen 3D altın küre (ataletli), kaide ve torus-knot hale
- 3D tilt + parlama efektli hizmet kartları, manyetik butonlar, özel imleç, scroll reveal, sayaçlar, yorum slaytı

## Görseller
Hero ve hizmet kartı görselleri Higgsfield (GPT Image 2.6) ile üretildi ve Higgsfield CDN'inden yükleniyor.
Kalıcı yayın için bu 4 görseli indirip `assets/` klasörüne koymanız ve `index.html` içindeki URL'leri güncellemeniz önerilir.

**Hero videosu:** Higgsfield'da üreteceğiniz videoyu `assets/hero.mp4` adıyla kaydedin; sayfa onu otomatik olarak arka planda (sessiz, döngüde) oynatır. Dosya yoksa 3D sahne tek başına çalışır.
Görsel yüklenemezse yerine degrade gösterilir.

## Notlar
- Randevu formu şu an istemci tarafında doğrulama yapar; gerçek gönderim için bir backend/form servisi bağlanmalıdır.
- Adres, telefon ve fiyatlar örnek verilerdir.
