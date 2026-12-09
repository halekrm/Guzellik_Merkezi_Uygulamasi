# Güzellik Merkezi Randevu Yönetim Sistemi

**Yazılım Güvencesi ve Testi** dersi kapsamında Python, Flask ve SQLite kullanılarak geliştirilen web tabanlı yönetim sistemidir.

## Ekip Üyeleri ve Görev Dağılımı
* **Hale Burçak Kırım:** Veritabanı mimarisi, Hizmet & Personel Yönetimi modülü ve testleri
* **Dilan Aksoy:** Akıllı Randevu, Çakışma Kontrolü & Seans/Paket Yönetimi modülü ve testleri

## Sistem Gereksinimleri
1. **Kullanıcı ve Yetki Yönetimi:** Sistemde Yönetici ve Müşteri rolleri bulunmalıdır.
2. **Hizmet Yönetimi:** Yönetici yeni hizmet ekleyebilmeli, güncelleyebilmeli ve pasife alabilmelidir. Negatif fiyat veya 0 dakika süre girilememelidir.
3. **Personel Yönetimi:** Uzman personel tanımlanabilmeli ve verebileceği hizmetlerle eşleştirilmelidir.
4. **Akıllı Randevu ve Çakışma Engelleme:** Seçilen hizmetin süresine göre bitiş saati otomatik hesaplanmalı; aynı uzmanın aynı saat aralığında çakışan ikinci bir randevu alması engellenmelidir.
5. **Seans ve Paket Takibi:** Çoklu seans paketi (örn. 6 seans cilt bakımı) olan müşterinin randevusu tamamlandığında kalan seans sayısı otomatik olarak 1 düşmelidir.

## Kurulum ve Testleri Çalıştırma
```bash
python -m venv venv
# Windows için: venv\Scripts\activate  | Mac/Linux için: source venv/bin/activate
pip install -r requirements.txt
pytest