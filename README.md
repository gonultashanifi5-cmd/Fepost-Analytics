# Fepost Analytics

## Sistem Analizi ve Tasarımı Dersi ve Turkcell Geleceği Yazanlar Veri Bilimi Projesi

Fepost Analytics, restoran ve kafelerin geçmiş satış kayıtlarını inceleyip gelecek yedi günlük ürün talebini tahmin eden Windows masaüstü uygulamasıdır. Fepost Online adisyon yazılımındaki gerçek satış kayıtlarına entegre edilebilecek bir veri bilimi modülü olarak geliştirilmiştir. Okul sunumu için bağımsız çalışır ve kurgusal bir veri seti içerir.

## Problem ve sistem analizi

Restoran ve kafe yöneticileri günlük satış miktarlarını, yoğun günleri ve hangi ürünlerin daha çok tercih edildiğini bilmek ister. Bu bilgiler ürün hazırlığını ve stok planlamasını destekler. Uygulama geçmiş satışları analiz eder ve tahmin modeliyle bir sonraki hafta için ürün adedi önerisi üretir.

| Sistem gereksinimi | Uygulamadaki karşılığı |
| --- | --- |
| Satış kayıtlarının alınması | CSV yükleme veya hazır örnek veri |
| Veri ön işleme | Eksik, geçersiz ve çakışan kayıtların tespiti |
| Veri analizi | Toplam ciro, satış adedi, günlük ortalama, ürün sıralaması |
| Veri görselleştirme | Günlük ciro, ürün sıralaması, haftanın günleri, tahmin grafikleri |
| Makine öğrenmesi | Random Forest ile yedi günlük talep tahmini |
| Model değerlendirme | Kronolojik test, MAE, RMSE ve geçen hafta karşılaştırması |
| Kullanıcı etkileşimi | Ürün seçimi, CSV dosyası yükleme, otomatik hesaplama |

### Kullanıcı ve akış

İşletme yöneticisi satış dosyasını yükler. Uygulama dosyayı kontrol eder, geçerli verileri Pandas ile hazırlar, satış göstergelerini hesaplar ve seçilen ürünün talebini tahmin eder. Masaüstü paneli sonuçları gösterir. Örnek veriler ve sonuçlar uygulamanın sekmelerinden incelenebilir.

```mermaid
flowchart LR
    A[CSV satış kaydı] --> B[Veri ön işleme]
    B --> C[Pandas ve NumPy]
    C --> D[Satış analizi]
    C --> E[Random Forest ve haftalık yöntem]
    E --> F[Model değerlendirme]
    D --> G[Masaüstü paneli]
    F --> G
```

## Kullanılan teknolojiler

- Python ve PySide6 (Qt). Windows masaüstü uygulaması.
- Pandas ve NumPy. Veri temizleme, birleştirme, özetleme ve sayısal işlemler.
- Scikit-learn. Random Forest Regressor ve hata ölçütleri.
- Qt Widgets ve QPainter. Satış grafikleri, filtreler ve analiz tabloları.
- GitHub. Proje kaynaklarının paylaşılması ve dokümantasyon.

## Veri seti

data/demo_sales.csv dosyası 1 Ocak – 30 Haziran 2026 aralığına ait tamamen kurgusal kafe satışlarını içerir. Gerçek müşteri veya işletme verileri kullanılmamıştır. Veriler generate_demo.py ile sabit rastgele tohum kullanılarak yeniden üretilebilir. Hafta içi ve hafta sonu farkları, zaman eğilimi, fiyat değişikliği ve rastgele dalgalanmalar simüle edilmiştir. Ön işleme göstermek için hatalı ve tekrarlanan kayıtlar da eklenmiştir.

| Sütun | Açıklama | Örnek |
| --- | --- | --- |
| satis_id | Benzersiz satış kaydı kimliği | S00001 |
| tarih | ISO biçimindeki satış tarihi | 2026-01-01 |
| urun | Ürün adı | Filtre kahve |
| adet | Pozitif tam sayı satış adedi | 32 |
| birim_fiyat | Türk lirası, ondalık ayraç nokta | 125.00 |

Bir satırın cirosu adet × birim fiyat olarak hesaplanır. Örnek veri toplulaştırılmış ürün-gün kayıtları içerir.

## Veri ön işleme ve analiz

1. Gerekli sütunlar ve tarih biçimi kontrol edilir.
2. Eksik kimlik, eksik ürün, geçersiz tarih, negatif veya kesirli satış adedi ve hatalı fiyatlar elenir.
3. Tamamen aynı kayıtlar tekilleştirilir. Aynı kimliğe ait çelişkili kayıtlar analiz dışında bırakılır.
4. Günlük satış ve ciro, ürün toplamları ve haftanın günlerine göre ortalama satışlar hesaplanır.
5. Veri aralığında kayıt olmayan günler sıfır satış olarak kabul edilir. Eksik aktarım söz konusuysa bu varsayım tahmini etkileyebilir ve panelde belirtilir.

Örnek veri sonucu 1.092 ham kayıt, 1.086 geçerli kayıt, 3 geçersiz kayıt, 1 tekrar ve 2 çakışan kayıttır. Analiz toplam 29.428 ürün ve 3.862.265,45 TL ciro hesaplamaktadır. Bunlar simüle edilmiş verilerdir.

## Makine öğrenmesi

Tahmin hedefi günlük satılan ürün adedidir. Kullanıcı tüm ürünleri veya tek bir ürünü seçebilir. En az 56 takvim günü gereklidir.

Random Forest Regressor, geçmiş 1, 7 ve 14 günün satışlarını, son 7 ve 14 günün ortalamalarını ve haftanın gününü kullanır. Model 100 karar ağacı, en fazla 8 derinlik ve sabit rastgele tohumla eğitilir. Gelecek yedi gün için tahminler birer gün ilerletilir ve önceki tahminler takip eden günlerin özelliklerinde kullanılır.

Son 14 gün test için ayrılır. İlk 7 günlük tahmin yalnızca önceki eğitim verileriyle yapılır. İkinci 7 günlük test, ilk haftanın gerçekleşen verileri kullanılabilir hale geldikten sonra yeniden eğitilir. Böylece gelecek tarihlerin gerçek satışları eğitimde kullanılmaz. Karşılaştırma olarak geçen haftanın aynı günündeki satış adedini kullanan yöntem uygulanır.

MAE, tahminlerin gerçek değerlerden ortalama mutlak farkını gösterir. RMSE, büyük hataları daha fazla ağırlıklandırır.

Örnek veri tüm ürünler için yerel test sonucu:

| Yöntem | MAE (adet) | RMSE (adet) |
| --- | ---: | ---: |
| Random Forest | 10,90 | 12,92 |
| Geçen hafta | 10,71 | 13,22 |

Bu örnekte geçen hafta yöntemi MAE ölçütünde küçük farkla daha iyi sonuç vermiştir. Uygulama işletmeye önerilen üretim adedini daha düşük MAE'ye sahip yöntemden alır ve her iki yöntemin geleceğe dönük tahminlerini de gösterir. Makine öğrenmesinin üstün olduğu varsayılmaz. Gerçek veride performans yeniden ölçülmelidir.

## Kurulum

Python 3.12–3.14 kullanarak proje klasöründe aşağıdaki komutları çalıştırın.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe run.py
```

Uygulama kendi masaüstü penceresinde açılır. Örnek veri otomatik yüklenir. Örnek CSV kaydet düğmesiyle örnek biçime erişebilir ve kendi verinizi yükleyebilirsiniz.

Windows kullanıcıları Python 3.12–3.14 kuruluysa Baslat.bat dosyasına çift tıklayarak gerekli bağımlılıkları kurabilir ve paneli açabilir.

Testleri çalıştırmak için: python -m unittest test_analytics.py

## Masaüstü ekranları

![Genel bakış](screenshots/dashboard.png)

![Talep tahmini](screenshots/forecast.png)

![Veri kalitesi](screenshots/quality.png)

EXE oluşturmak için proje klasöründe `python -m pip install pyinstaller` ve `python -m PyInstaller --onefile --windowed --name Fepost-Analytics --add-data "data;data" run.py` komutlarını çalıştırın. Dosya `dist/Fepost-Analytics.exe` konumunda oluşur.

## Proje yapısı

| Dosya | Görevi |
| --- | --- |
| desktop.py | Qt masaüstü arayüzü |
| run.py | Masaüstü uygulamasını başlatır |
| app.py | İlk prototipin FastAPI giriş noktası |
| analytics.py | Veri ön işleme, analiz, özellik üretimi ve tahmin |
| generate_demo.py | Tekrar üretilebilir kurgusal veri |
| data/demo_sales.csv | Örnek satış kayıtları |
| static/ | İlk web prototipinin arayüzü |
| requirements.txt | Python bağımlılıkları |

## CRISP-DM proje döngüsü

İş anlayışı aşamasında restoranın talep planlama sorusu belirlenmiştir. Veriyi anlama aşamasında sütunlar, satış dağılımları ve veri kalitesi incelenmiştir. Hazırlama aşamasında hatalı kayıtlar temizlenmiş ve günlük satış özellikleri oluşturulmuştur. Modelleme aşamasında Random Forest eğitilmiş, değerlendirme aşamasında geçmiş test döneminde hatalar karşılaştırılmıştır. Kullanıma alma aşamasında model masaüstü uygulamasına eklenmiştir.

## Sonuç

Uygulama, Turkcell eğitimindeki Python, veri ön işleme, veri manipülasyonu, istatistik, görselleştirme, makine öğrenmesi ve proje döngüsü konularını tek sistemde uygular. Önümüzdeki geliştirme adımı gerçek Fepost satış kayıtları üzerinde daha uzun dönemli değerlendirme ve ürün bazında stok planlamasıdır.

## Eğitim kaynakları

- [Turkcell Geleceği Yazanlar Veri Manipülasyonu](https://gelecegiyazanlar.turkcell.com.tr/egitimler/veri-manipulasyonu)
- [Veri Ön İşleme](https://gelecegiyazanlar.turkcell.com.tr/egitimler/veri-on-isleme)
- [Veri Görselleştirme](https://gelecegiyazanlar.turkcell.com.tr/egitimler/veri-gorsellestirme)
- [Veri Bilimi Proje Döngüsü](https://gelecegiyazanlar.turkcell.com.tr/egitimler/veri-bilimi-proje-dongusu)
- [Makine Öğrenmesi](https://gelecegiyazanlar.turkcell.com.tr/egitimler/makine-ogrenmesi)
