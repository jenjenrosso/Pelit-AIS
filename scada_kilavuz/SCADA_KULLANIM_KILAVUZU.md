# Pelit RES — Nordex Control 23.9.20 SCADA Kullanım Kılavuzu

> **Salt Okunur (Read-Only) İnceleme Notu:** Bu kılavuz hazırlanırken hiçbir türbin, trafo merkezi veya kontrol sistemi çalıştırılmamış, durdurulmamış, sıfırlanmamış veya parametre değişikliği yapılmamıştır. Tüm ekran görüntüleri yalnızca gezinme/görüntüleme modunda alınmıştır.

---

## 1. Sistem Genel Bilgileri

| Özellik | Değer |
| :--- | :--- |
| **Santral Adı** | Pelit |
| **SCADA Sürümü** | Nordex Control `23.9.20` (`23.9.20.83ddf14`) |
| **Birim Sayısı** | 15 Toplam (14 Türbin + 1 Trafo/Grup Merkezi `01TUR50967`) |
| **Örnek Oturum Kullanıcısı** | `RIZKOC` (Erişim Seviyesi: `270`, Tip: `GROUP1`) |
| **Arayüz Düzeni** | Üst Alarm Bandı + Canlı Güç Şeridi + Sol Ana Menü + Orta İçerik Alanı + Alt Durum Çubuğu |

### Arayüzün Sabit Bölgeleri
- **Üst Alarm Bandı:** En güncel aktif alarmları (birim adı, tarih, saat, açıklama ve `FM` hata kodu) anlık olarak gösterir.
- **Canlı Güç ve Tarih Şeridi:** Seçili birim/grup için aktif güç (`MW`), reaktif güç (`Mvar`), görünür güç (`MVA`), sistem tarih/saati ve sağ üstte `GROUPS` / birim seçici açılır listelerini barındırır.
- **Sol Ana Menü:** `Start`, `Farm`, `Group`, `Logs` ve `Reports` olmak üzere 5 ana bölümden oluşur.
- **Alt Durum Çubuğu:** Aktif ekranı veya son alınan satır/kayıt bilgisini gösterir (ör. `Alarm log received: 100 rows`).

---

## 2. Ana Menü Bölümleri

### 2.1. Start (Başlangıç)

![Start - Login Ekranı](01_start_login.png)

Oturum açma bilgilerini ve pencere yönetimi seçeneklerini içerir.

- **Üst Sekmeler:** `Login`, `Options`
- **Nordex Control Login:** Şifre değiştirme (`Change Password`) ve program kapatma (`Close Program`) butonları yer alır.
- **Window State:** Açık pencerelerin konum/durumunu kaydetme (`Store Windows`), geri yükleme (`Restore Windows`) ve kapatma (`Close Windows`) işlemleri yapılır.
- **Login Data:** Aktif kullanıcı adı (`Operator`), yetki seviyesi (`Access level`), bağlı birim (`Name`, `Type`, `Number`) ve paket (`Bundle ID`) bilgilerini görüntüler.

---

### 2.2. Farm (Santral Genel Görünümü)

![Farm - Overview Ekranı](02_farm.png)

Pelit RES sahasındaki tüm türbinlerin ve grup merkezinin anlık durumunu tek ekranda özetler.

- **Üst Sekmeler:** `Overview`, `Table`, `Map`
- **Birim Kartları:** Her türbin kartında sırasıyla şu anlık değerler bulunur:
  - Rüzgar hızı (`m/s`)
  - Anlık aktif güç (`kW`)
  - Toplam enerji üretimi (`MWh`)
  - Erişilebilirlik oranı (`%`)
  - Durum / hata kodu (`OK` veya `FMxxxx`)
- **Renk Göstergeleri:**
  - **Kırmızı başlık:** Hata / Alarm durumu (ör. `01TUR50967`, `08TUR94983`)
  - **Sarı başlık:** Uyarı / Bilgi veya aktif durum mesajı (`FM` kodu bulunan türbinler)
  - **Mavi başlık:** Normal çalışma (`OK`)
- **Sağ Panel:**
  - **Unit Group:** `01TUR50967` ve altındaki bileşenlerin (`01CWE50967`, `01MFR50967`) bağlantı durumunu listeler.
  - **Overview Özeti:** Toplam (`15 Total`), sorunsuz (`13 OK`), hatalı (`2 Error`) ve bağlı (`15 Conn`) birim sayılarını gösterir.

---

### 2.3. Group (Grup Görünümü)

![Group - Overview Ekranı](03_group.png)

Grup merkezini (`01TUR50967`) ve bağlı alt birimleri (`01CWE50967`, `01MFR50967`) hiyerarşik olarak gösterir.

- **Üst Sekmeler:** `Overview`
- **01TUR50967 (Ana Grup):** Aktif güç (`MW`), reaktif güç (`Mvar`), görünür güç (`MVA`), gerilim (`kV`) ve durum kodu (`FM173`).
- **01CWE50967:** Grup kontrol birimine ait elektriksel değerler ve aktif hata kodu.
- **01MFR50967:** Şebeke/ölçüm rölesi değerleri (`kV`, `kW`, `kvar`, frekans `Hz` ve durum bilgisi `OK`).

---

### 2.4. Logs (Kayıtlar ve Alarmlar)

![Logs - Alarm Log Ekranı](04_logs.png)

Geçmiş ve aktif alarmları ile 10 dakikalık ölçüm verilerini incelemek ve dışa aktarmak için kullanılır.

- **Üst Sekmeler:**
  - `Alarm Log`: Geçmiş alarm ve olay kayıtları
  - `Active Alarms`: Şu anda devam eden aktif alarmlar
  - `10 min. Values`: 10 dakikalık zaman serisi verileri
- **Alt Sekmeler:** `Selection` (filtre/seçim kriterleri) ve `Visualisation` (tablo görünümü).
- **Tablo Sütunları:** `Index`, `Date`, `Time`, `Oper`, `Unit`, `Name` (`FM`/`FE` kodu), `Message`, `Origin`, `Group`, `Status` (`ON`/`OFF`).
- **Aksiyon Butonları:**
  - **Export:** Ekrandaki kayıtları dosya olarak dışa aktarır.
  - **Refresh:** Tabloyu sunucudan en güncel verilerle yeniler.

---

### 2.5. Reports (Raporlar)

![Reports - Wind Farm Ekranı](05_reports.png)

Santral geneli günlük, aylık ve performans raporlarının oluşturulduğu ekrandır.

- **Üst Sekmeler:** `Wind Farm`, `Export`
- **Alt Sekmeler:** `Selection` (rapor ve tarih seçimi) ve `Visualisation` (rapor önizleme).
- **Select Report Listesi:**
  - `Daily Wind Farm Report` — Günlük santral raporu
  - `Monthly Wind Farm Report` — Aylık santral raporu
  - `Wind Farm Performance Report` — Santral performans raporu
- **Select Date:** `Date from` alanından gün/ay/yıl seçilerek ilgili dönem için rapor görüntülenir.

---

## 3. Ekran Görüntüsü Dosya Listesi

| Dosya | Açıklama |
| :--- | :--- |
| `01_start_login.png` | Start → Login (oturum ve pencere yönetimi) |
| `02_farm.png` | Farm → Overview (14 türbin + trafo merkezi) |
| `03_group.png` | Group → Overview (grup ve alt birimler) |
| `04_logs.png` | Logs → Alarm Log (alarm tablosu ve dışa aktarma) |
| `05_reports.png` | Reports → Wind Farm (rapor türleri ve tarih seçimi) |
