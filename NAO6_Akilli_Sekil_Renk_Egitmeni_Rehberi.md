# NAO6 – Akıllı Şekil & Renk Eğitmeni (Çocuklar İçin Etkileşimli Öğretmen) Proje Rehberi

Bu doküman, **NAO6** insansı robotu kullanarak çocuklar için etkileşimli bir **"Akıllı Şekil & Renk Eğitmeni"** projesinin mimarisini, teknoloji seçimlerini, mekanik kısıtlarını, simülasyon stratejisini ve uygulama adımlarını özetler.

---

## 1. Proje Özeti ve Senaryo

* **Amaç:** NAO6 robotunun, süngerden yapılmış renkli geometrik şekilleri (kırmızı, yeşil, mavi vb. renklerde üçgen, kare, yuvarlak) algılaması, eliyle tutup kaldırması ve çocuklara *"Bakın bu şekil üçgen, rengi kırmızı!"* gibi ifadelerle etkileşimli olarak öğretmesi.
* **Neden Sünger?** Sünger hem çok hafiftir (NAO6 kolunun düşük taşıma kapasitesine uygundur) hem de el motoru sıktığında esneyerek dişlilere zarar vermez.

---

## 2. Teknoloji Seçimi: Neden VLM + BT + Kinematik? (Neden VLA Değil?)

Bu projede **ROS 2 + VLM + Behavior Tree (BT) + Klasik Kinematik (IK)** mimarisi en doğru ve uygulanabilir yaklaşımdır.

### VLM vs. VLA Karşılaştırması (Proje Özelinde)

| Kriter | VLM (Görsel-Dil Modeli) | VLA (Görsel-Dil-Eylem Modeli) |
| :--- | :--- | :--- |
| **Girdi** | Kamera görüntüsü + Doğal dil komutu | Kamera görüntüsü + Komut + Eklem/Konum durumu |
| **Çıktı** | Anlamsal karar, nesne/renk tespiti, konum/JSON, diyalog metni | Doğrudan düşük seviye motor/eklem komutları |
| **Bu Projedeki Uygunluğu** | **Çok Yüksek (Önerilen)** | **Düşük / Gereksiz Karmaşıklık** |

### VLA Yerine VLM Kullanmanın 4 Temel Nedeni
1. **Projenin Odak Noktası Etkileşimdir:** Robotun temel işi sahneyi anlamak, doğru nesneyi seçmek, çocukla konuşmak ve güvenli jestler yapmaktır. VLA ise dağınık ortamda karmaşık fiziksel manipülasyon içindir; tek başına pedagojik diyalog üretmez.
2. **Hazır NAO6 VLA Modeli Yoktur:** VLA kullanmak için NAO6 ile yüzlerce kez teleoperasyon yaparak fiziksel veri toplamak ve modeli sıfırdan/ince ayarla eğitmek gerekir.
3. **NAO6 Donanım Kısıtları:** NAO6 sosyal etkileşim (HRI) robotudur; 3 parmaklı basit tutucuları ve eklemlerindeki mekanik boşluklar (backlash) nedeniyle sinir ağından çıkan milimetrik VLA komutlarıyla tutma başarısı düşebilir.
4. **Çocuklarla Güvenlik (Deterministik Kontrol):** VLM sadece algı ve karar üretir; fiziksel hareketleri ise **Behavior Tree (BT)** önceden test edilmiş güvenli yörüngeler ve animasyonlarla yönetir. Beklenmedik ani kol hareketi riski ortadan kalkar.

> **Ne zaman VLA düşünülürdü?** Eğer hedef sadece *"NAO6 masadaki dağınık blokları hiç kinematik kodu yazmadan tutup ayırsın"* gibi bir Ar-Ge deneyi olsaydı, tutma aşaması için VLA (ör. LeRobot / Diffusion Policy) araştırılabilirdi.

---

## 3. Donanım ve Mekanik Gerçekler (NAO6 + Sünger Tasarımı)

### NAO6 Dahili Donanım Kısıtı
* **İşlemci:** Intel Atom E3845 (4 çekirdek, 1.91 GHz)
* **RAM:** 4 GB DDR3
* **İşletim Sistemi:** NAOqi OS
* **Kritik Sonuç:** NAO6 kendi üzerinde bir VLM modelini çalıştıramaz. **İstemci–Sunucu (Offloading)** mimarisi kurulmalıdır.

### Fiziksel Tutma İçin Mekanik İpuçları
1. **Sünger Kalınlığı ve Formu:** NAO6'nın parmak açıklığı sınırlıdır (~3–4 cm) ve tüm parmaklar tek motorla birlikte kapanır. İnce (1 cm) düz bir süngeri masadan kaldırmak zordur.
   * **Çözüm:** Süngerleri **3–4 cm kalınlığında prizma/blok** şeklinde kesin veya arkalarına NAO'nun avucuna oturacak küçük bir **tutma kulpu/çıkıntı** ekleyin. Mümkünse şekilleri masada dik duracakları basit bir stant/tepsi üzerinde sunun.
2. **Denge ve Çalışma Pozisyonu:** NAO6 ayaktayken masaya doğru uzanırsa dengesini kaybedebilir.
   * **Çözüm:** Robotu masanın karşısında **oturur (Sit/Crouch)** veya sabit destekli bir pozisyonda tutarak sadece **kol eklemleriyle** uzanmasını sağlayın.

---

## 4. Sistem Mimarisi (ROS 2 + VLM + BT)

Sistem iki ana katmandan oluşur:

### A. Robot Tarafı (NAO6)
* **`naoqi_driver2`** (resmi ROS 2 köprüsü) ile robot ağ üzerinden harici bilgisayara bağlanır.
* Sensör verilerini (üst/alt kamera görüntüleri, mikrofon, eklem açıları) ROS 2 topic'lerine yayınlar.
* Harici PC'den gelen eklem hareketi, konuşma (NAOqi Text-to-Speech) ve göz LED komutlarını uygular.

### B. Harici GPU'lu Bilgisayar (ROS 2 Ağı)
1. **VLM Düğümü (Node):**
   * NAO6 kamerasından gelen görüntüyü alır.
   * Şekil/renk tespiti ve konum/bölge bilgisini yapılandırılmış formatta (ör. JSON: `{"sekil": "ucgen", "renk": "kirmizi", "bolge": "sol"}`) çıkarır.
   * Çocukla etkileşimde verilecek pedagojik yanıtları üretir.
2. **Kinematik / Hareket Düğümü:**
   * Hedeflenen şeklin konumuna göre NAO'nun Ters Kinematik (Inverse Kinematics) / önceden tanımlı güvenli kol yörüngelerini çalıştırır (`LShoulderPitch`, `LElbowRoll`, `LHand` vb.).
3. **Behavior Tree (BT) Yöneticisi (`BehaviorTree.CPP` veya `py_trees`):**
   * Tüm senaryonun orkestrasyonunu deterministik olarak yönetir.

### Örnek Behavior Tree (BT) Akışı
1. **Selamlama:** Çocukla göz teması kur, el salla ve *"Merhaba! Bugün şekilleri öğrenelim"* de.
2. **Gözlem (VLM):** Masadaki şekillere bak, sıradaki hedefi seç (ör. kırmızı üçgen).
3. **Uzanma ve Tutma:** Hedef bölgeye kolu uzat → Parmakları kapat (`closeHand`) → Kolu çocuğa doğru kaldır.
4. **Anlatım (TTS):** *"Bakın bu şekil üçgen, rengi kırmızı! Üç tane kenarı vardır."*
5. **Etkileşim / Soru-Cevap (Opsiyonel):** Çocuğun gösterdiği başka bir şekli VLM ile kontrol et; doğruysa alkış animasyonu ve yeşil LED, yanlışsa nazikçe ipucu ver.
6. **Bırakma:** Şekli güvenli şekilde masaya geri bırak ve sonraki şekle geç.

---

## 5. Simülasyon Ortamı: Webots + `webots_ros2`

Fiziksel robota geçmeden önce yazılım mimarisinin tamamı **Webots** simülasyon ortamında test edilebilir.

* **Neden Webots?**
  * İçinde hazır **NAO robot modelleri** (parmak eklemleri hareketli modeller dahil) bulunur. Webots'taki V5 modeli, NAO6 ile aynı gövde ölçülerine ve eklem isimlerine (`HeadYaw`, `LShoulderPitch`, `LHand` vb.) sahiptir.
  * Resmi **`webots_ros2`** paketi ile doğrudan ROS 2 (Humble / Jazzy) düğümlerine bağlanır.
* **Simülasyonda Neler Test Edilebilir?**
  * Masaya konulan 3D renkli şekillerin (kutu, silindir, üçgen prizma) NAO'nun simüle edilmiş kamerasından (`CameraTop` / `CameraBottom`) VLM'e akması ve VLM'in bunları doğru tanıması.
  * BT akışının sırasıyla çalışması.
  * Kolun masaya/diğer cisimlere çarpmadan uzanması, parmakların kapanması ve cismin görüş alanına kaldırılması.
  * *Not:* Simülasyonda NAO hoparlörü olmadığı için konuşma çıktıları terminale yazdırılabilir veya PC hoparlöründen TTS ile oynatılabilir.
* **Sim-to-Real (Simülasyondan Gerçeğe) Farkları:**
  * Webots nesneleri varsayılan olarak sert (*rigid body*) simüle eder; gerçek süngerin sıkıldığında ezilmesi ve parmak sürtünmesi gerçek robotta farklıdır.
  * Gerçek NAO6'da eklem boşlukları (backlash) ve motor ısınması vardır.
  * Bu nedenle **tüm yazılım/VLM/BT/görüş açısı testleri Webots'ta bitirilip**, sadece son sıkma açısı ve masa yüksekliği kalibrasyonu gerçek süngerlerle yapılmalıdır.

---

## 6. Adım Adım Geliştirme Yol Haritası

1. **Faz 1 – Simülasyon Temeli:**
   * Ubuntu üzerinde ROS 2 (Humble veya Jazzy), Webots ve `webots_ros2` kurulumunu yapın.
   * `nao_demo.wbt` sahnesini açıp masa ve renkli 3D şekiller ekleyin.
   * ROS 2 üzerinden NAO'nun kamera görüntüsünü okuyup kol eklemlerini hareket ettiren temel düğümü yazın.
2. **Faz 2 – VLM ve BT Entegrasyonu:**
   * Kamera topic'ini dinleyen VLM düğümünü kurun (yerel VLM veya API).
   * `py_trees` veya `BehaviorTree.CPP` ile *"Bak → Uzan → Tut → Kaldır → Anlat → Bırak"* ağacını kodlayın.
   * Tüm akışı Webots üzerinde uçtan uca doğrulayın.
3. **Faz 3 – Gerçek NAO6'ya Geçiş ve Kalibrasyon:**
   * `naoqi_driver2` ile gerçek NAO6'yı aynı ROS 2 ağına bağlayın.
   * 3–4 cm kalınlığında (veya tutma kulplu) sünger şekilleri ve masa yüksekliğini test edin.
   * Oturur/sabit pozisyonda el sıkma açısını ve kol yörüngelerini gerçek donanıma göre kalibre edin.
