# Week 3 — Inventory updates and order reservations

## Local verification / Yerel doğrulama

Week 2 ortamını kullandım. Bağımlılıklar requirements.txt ile eşleşti.
Aşağıdaki komutlar Week 3 dizininde çalıştırıldı. Yeni kurulum için README'deki
sanal ortamı oluşturup PY=.venv/bin/python kullanın.

```sh
export PY="$HOME/Projects/azure-aks-inventory-order-processing/.venv/bin/python"
$PY -m unittest -v && $PY test_week3.py
```

Her test geçici dizinde ayrı SQLite dosyası, gerçek Uvicorn HTTP sunucusu
(127.0.0.1) ve gerektiğinde ayrı worker süreçleri kullanır. Demo da izoledir.

| Check | Gözlenen sonuç |
|---|---|
| test_inventory (TC-001, 005) | +5 ve −2 sonucu 3. Tekrar, çakışma, taşma ve reddedilmiş olay stoğu değiştirmedi. |
| test_restart_and_replay (TC-002, 003, 005, 008) | API yeniden başladıktan sonra aynı kimlik ve tek outbox kaydı korundu. 4 birimden 2 ayrıldı. 3 birimlik sipariş reddedildi ve ikmal sonrası tekrarında da reddedilmiş kaldı. |
| test_last_unit (TC-004) | İki worker, bir Reserved, bir OutOfStock, kalan 0. |
| test_duplicate_requests (TC-005) | Dört paralel tekrar sonucunda stok 3, tek sipariş kimliği ve tek outbox satırı. |
| test_validation (TC-006) | Bilinmeyen ürün 404, geçersiz miktarlar 422, sipariş kaydı yok. |
| test_rollback (TC-007, manual retry) | SQL trigger ile outbox yazımı durdurulunca sipariş oluşmadı. Durum yazımı durdurulunca stok 2 ve durum Pending kaldı. Tekrar çalıştırınca stok 1 oldu. |

Son koşu 6/6 OK (2.602 s). Demo çıktısı özetle P ürünü için 1 birim,
ilk sipariş Pending → Reserved (0), ikinci Pending → OutOfStock (0).

## API and design decisions / Tasarım kararları

- **Stock delta** — POST /inventory/events gövdesi
  `{"event_id":"delivery-1","product_id":"P","delta":5}`.
  Pozitif fark yeni ürün açabilir. Negatif fark mevcut stoktan düşer.
  Sıfır geçersizdir. Stok 0 ile 2^63−1 arasında kalır.
  GET /inventory/P güncel stoğu getirir. Olaylar geliş sırasıyla işlenir.
- **Durable idempotency** — Stok farkı ve olay sonucu aynı SQLite işleminde
  saklanır. Aynı event_id ilk sonucu döndürür. Farklı içerik 409 verir.
  Stok sınırı nedeniyle reddedilen olay da kaydedilir (409). İkmalden sonra
  yeni bir düzeltme için yeni kimlik gerekir.
- **Validation** — Kimliklerin çevresindeki boşluklar temizlenir, uzunluk
  1–128 karakterdir. Miktar pozitif, fark işaretli tam sayıdır. JSON metni,
  kesir ve boolean kabul edilmez. Ürünü önce oluşturun. Bilinmeyen ürünle
  sipariş 404 döner, böylece worker için çözümsüz Pending kayıt oluşmaz.
- **Transactional outbox** ([ADR 0003](adr/0003-order-status.md)) —
  POST /orders için `{"product_id":"P","quantity":2}` ve isteğe bağlı
  `Idempotency-Key: checkout-1` gönderin. Pending, OrderSubmitted ve varsa
  anahtar birlikte kaydedildikten sonra HTTP 202 döner. Aynı anahtar aynı
  siparişi güncel durumuyla getirir, farklı içerik 409 verir. Anahtarsız her
  istek Week 2 uyumluluğu için yeni sipariştir. Anahtarlar veritabanı genelinde
  benzersizdir. Yeni tablolar mevcut kayıtları silmeden eklenir.
- **Atomic reservation** ([ADR 0002](adr/0002-stock-reservation.md)) —
  README'deki worker komutu sipariş kimliğiyle çalışır. BEGIN IMMEDIATE
  yazma işlemlerini sıraya alır. Koşullu UPDATE yeterli stok varsa düşer.
  Sonuç aynı işlemde kaydedilir. GET /orders/{order_id} ile izlenir.
  Stok olayları yerelde eşzamanlı olarak API içinde uygulanır, siparişler
  ayrı worker tarafından işlenir.

Bu kontroller yerel SQLite kapsamındadır. Event Hubs yayını, otomatik retry,
quarantine, 100 eşzamanlı istek yük testi, Week 4 Azure SQL karşılaştırması
ve Week 5 altyapısı bu sonuçlara dahil değildir.
