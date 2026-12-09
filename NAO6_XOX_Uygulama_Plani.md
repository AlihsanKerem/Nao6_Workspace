# NAO6 Fiziksel Tahtada VLM Hakemli & Minimax Rakip XOX Oyunu — Uygulama Planı

> **Not:** Bu plan, [NAO6_Akilli_Sekil_Renk_Egitmeni_Rehberi.md](file:///c:/Users/Aliihsan/Desktop/T%C3%BCm%20Kod%20Projeleri/NAO6/NAO6_Akilli_Sekil_Renk_Egitmeni_Rehberi.md) belgesindeki **ROS 2 + VLM + Behavior Tree (BT) + Klasik Kinematik** mimarisini temel alır ve önce **Webots** simülasyonunda uçtan uca doğrulama, ardından **gerçek NAO6 (`naoqi_driver2`)** kalibrasyonu prensibiyle adım adım ilerler.

## Hedef Açıklaması (Goal Description)
NAO6 insansı robotunun, karşısındaki 3x3 fiziksel bir oyun tahtası üzerinde çocuklarla ve yetişkinlerle **XOX (Tic-Tac-Toe)** oynayabilmesini sağlamak.
* **Fiziksel Taşlar:** Tutma ve bırakma güvenliği için küp/prizma formunda kesilmiş, renk ve sembolle ayrılmış (ör. Mavi **X** / Kırmızı **O**) sünger bloklar.
* **Algı (Hibrit CV + VLM):** Tahtanın 4 köşesindeki ArUco işaretçileriyle OpenCV üzerinden perspektif düzeltme (kuşbakışı 3x3 ızgara), ardından VLM ile taş/hücre durumu doğrulama, hile/hata hakemliği ve sosyal diyalog üretimi.
* **Oyun Zekâsı:** Ayarlanabilir zorluk seviyeli (Kolay / Orta / Yenilmez) deterministik **Minimax** algoritması.
* **Orkestrasyon:** `py_trees` tabanlı Behavior Tree (BT) ile güvenli, deterministik oyun döngüsü.

---

## Sistem Mimarisi Özeti

```mermaid
flowchart LR
    NAO["NAO6 / Webots NAO\n(Kamera, Eklem, TTS, Dokunma)"] <-->|"ROS 2 Topics / Services"| Perception["1. Algı Düğümü\n(OpenCV ArUco + VLM)"]
    Perception -->|"BoardState JSON\n(9 hücre + hakem notu)"| BT["2. Behavior Tree\n(py_trees Orkestratör)"]
    BT <-->|"Tahta Durumu / En İyi Kare"| Minimax["3. Oyun Motoru\n(Minimax + Zorluk)"]
    BT -->|"Hedef Kare (1-9)"| Motion["4. Hareket & Kinematik\n(Sabit Yörüngeler + IK)"]
    Motion -->|"Eklem Açıları / El"| NAO
    BT -->|"Konuşma + Jest"| NAO
```

---

## User Review Required

> [!IMPORTANT]
> **1. Fiziksel Tahta ve Sünger Ölçüleri (Donanım Kısıtı)**
> NAO6'nın kol erişim mesafesi (~20–25 cm) nedeniyle tahta toplamda **15x15 cm** (veya en fazla **18x18 cm**) olmalıdır. Her kare **5x5 cm** (veya 6x6 cm), sünger küpler ise **3.5x3.5x3.5 cm** (veya 4x4x4 cm) boyutunda kesilmelidir. Arka sıradaki karelere yetişebilmek için robot **oturur (`Sit`)** veya masaya sabitlenmiş pozisyonda durmalı ve sol sütuna sol kol, sağ sütuna sağ kol uzanmalıdır.

> [!NOTE]
> **2. Geliştirme Ortamı: Hibrit Docker + Native Webots**
> Mevcut çalışma dizinindeki dosyalar (`nao_python.bat`, `core/`, `motion/`) Windows üzerinde doğrudan `NAOqi` Python 2.7 SDK'sı ile çalışacak şekilde hazırlanmıştır. Planlanan **ROS 2 (`webots_ros2`, `naoqi_driver2`, `py_trees`)** mimarisi için ekip içi taşınabilirlik amacıyla **Hibrit Docker + Native Webots** modeli seçilmiştir:
> * **Windows (Native):** Webots R2025a doğrudan Windows üzerinde tam GPU hızlandırmasıyla çalışır.
> * **Docker (Ubuntu 22.04 + ROS 2 Humble):** Tüm ROS 2 düğümleri, `py_trees`, OpenCV, VLM ve `naoqi_driver2` Docker container'ı içinde çalışır ve `<extern>` controller olarak Windows'taki Webots'a bağlanır.

---

## Alınan Mimari Kararlar

1. **Çalışma Ortamı:** **Hibrit Docker + Native Webots** (`Dockerfile` + `docker-compose.yml` ile Ubuntu 22.04 + ROS 2 Humble).
2. **VLM Mimarisi (Sağlayıcıdan Bağımsız):** `BaseVLMProvider` soyut arayüzü üzerinden modüler yapı kurulacaktır. İlk prototip ve çıktı doğrulaması için bulut API (Gemini / OpenAI) ile başlanacak; istenirse konfigürasyon üzerinden yerel modele (Ollama / vLLM + Qwen2.5-VL vb.) geçiş yapılabilecektir.
3. **Aşamalı Teslimat Stratejisi *(Şimdilik Açık)*:** Hareket kontrolcüsü hem `/xox/point_at_cell` (işaret etme) hem de `/xox/pick_and_place_cell` (sünger küp alıp koyma) servislerini destekleyecek şekilde yazılacaktır. Fiziksel robotta hangisinin teslimat kapsamına alınacağına Faz 3 ve Faz 5 testlerinde karar verilecektir.
4. **Sıra Geçişi (Otomatik Algı + Yedek Tetikleyici):** Birincil yöntem olarak robotun kamera üzerinden oyuncunun hamlesini kendi algılaması (*tahta üzerindeki hareket bittikten 1–1.5 saniye sonra görüntü stabilizasyonu ile okuma*) uygulanacaktır. Hatalı tetiklemeleri önlemek için yedek olarak kafa dokunma sensörü / ROS 2 servis tetikleyicisi de aktif tutulacaktır.

---

## Proposed Changes (Adım Adım Yol Haritası)

Tüm yeni ROS 2 kodları çalışma alanında oluşturulacak `ros2_ws/src/nao6_xox/` paketi altında modüler olarak yapılandırılacaktır.

### Faz 0: Docker Altyapısı ve Çift Yönlü Haberleşme (Atomik Adımlar)
*Amaç: Projenin en yüksek teknik riskli kısmı olan ortam ve donanım haberleşmesini en küçük bağımsız parçalara bölerek çözmek; mevcut Python 2.7 (`core/`, `motion/`, `nao_python.bat`) klasörlerine dokunmadan yanına temiz bir ROS 2 iskeleti kurmak ve hem Webots'un hem gerçek NAO6'nın birebir aynı ROS 2 sözleşmesiyle konuştuğunu doğrulamak.*

#### Adım 0.1 — Boş İskelet ve ROS 2 Humble Docker İmajı
* **[NEW] `docker/Dockerfile` & `docker-compose.yml` & `ros2_ws/src/nao6_xox/`**
  * Ubuntu 22.04 + ROS 2 Humble temel imajı ve boş `nao6_xox` paketi oluşturulur (`ros2_ws/` volume olarak bağlanır).
  * **Geçti Kriteri:** `docker compose up` ile container ayağa kalkar ve içeride `ros2 topic list` hatasız çalışır.

#### Adım 0.2 — Ağ ve Port Erişimi Doğrulaması (Host & Robot)
* **Kapsam:** Paket kurulumundan önce Docker/WSL2 ağ katmanı tek başına test edilir.
* Docker içinden Windows host'a (`host.docker.internal`) ve gerçek NAO6'nın `9559` portuna (`config.json` içindeki `nao.local` veya doğrudan IP) TCP erişimi doğrulanır (`nao.local` mDNS çözülmezse IP / `network_mode` kararı burada netleştirilir).
* **Geçti Kriteri:** Container içinden hem Windows host'a hem de robotun `9559` portuna bağlantı kurulabilir.

#### Adım 0.3 — Ortak Haberleşme Sözleşmesi (Topic/Servis Standardı)
* **[NEW] `ros2_ws/src/nao6_xox/config/topics.yaml`**
  * Hem Webots hem gerçek NAO6'nın kullanacağı standart ROS 2 topic/servis isimleri (ör. `/nao/camera/bottom/image_raw`, `/joint_states`, `/nao/say`) sabitlenir.
  * **Geçti Kriteri:** İki ortam için tekil topic/servis eşleme sözleşmesi yazılı ve netleşmiş olur.

#### Adım 0.4 — Webots `<extern>` Köprüsü (Faz 0A)
* **[MODIFY] `docker/Dockerfile` (`webots_ros2`)** & **[NEW] `ros2_ws/src/nao6_xox/worlds/nao_base_table.wbt` & `launch/sim_bringup.launch.py`**
  * Temel NAO modeli (`controller "<extern>"`) ile Docker içinden Windows'taki Webots'a (`WEBOTS_CONTROLLER_URL`) bağlanılır.
  * **Geçti Kriteri:** Docker'daki ROS 2 üzerinden Webots'tan kamera görüntüsü ve `/joint_states` okunur, 1 ekleme test hareket komutu gönderilir.

#### Adım 0.5 — Gerçek Robot Paket Kurulumu (`naoqi_driver2`)
* **[MODIFY] `docker/Dockerfile`**
  * Docker imajına `naoqi_driver2` (ve `libqi` / ROS 2 Humble uyumlu bağımlılıkları) kurulup derlenir.
  * **Geçti Kriteri:** `ros2 pkg list` içinde `naoqi_driver2` görünür ve düğüm hatasız başlatılabilir.

#### Adım 0.6 — Gerçek NAO6 Bağlantı ve Smoke Testi (Faz 0B)
* **[NEW] `ros2_ws/src/nao6_xox/launch/real_nao6_bringup.launch.py`**
  * Docker içinden `naoqi_driver2` ile gerçek robota bağlanıp Adım 0.3'teki topic/servis isimleriyle (`CameraBottom`, `/joint_states`, `ALMotion`, `ALTextToSpeech`) birebir eşleme yapılır.
  * **Geçti Kriteri:** Gerçek robottan canlı kamera karesi alınır, eklem açıları okunur ve TTS ile *"Bağlantı başarılı"* + basit el sallama komutu çalışır.

---

### Faz 1: Çekirdek Oyun Mantığı ve Sözleşmeler (Saf Python — Donanımdan Bağımsız)
*Amaç: XOX kurallarını, Minimax algoritmasını ve tahta veri yapılarını %100 test edilmiş hale getirmek.*

#### [NEW] `ros2_ws/src/nao6_xox/nao6_xox/game_engine.py`
* `BoardState` veri modeli (9 elemanlı liste: `"EMPTY"`, `"X"`, `"O"`, sıra bilgisi, kazanan/berabere durumu).
* `Minimax` algoritması + Alfa-Beta budaması.
* Zorluk seviyeleri:
  * `easy`: Rastgele geçerli kare seçer (çocuklar için).
  * `medium`: %50 optimal Minimax, %50 rastgele (yetişkinlerle keyifli oyun).
  * `hard`: Tam optimal Minimax (yenilmez mod).
* Hamle geçerlilik ve hile/anormallik kontrolü (`validate_transition(prev_board, curr_board)`): Aynı turda birden fazla taş eklendiyse veya eski bir taş silindiyse hata kodu döner.

#### [NEW] `ros2_ws/src/nao6_xox/tests/test_game_engine.py`
* Kazanma, berabere, `easy/medium/hard` hamle seçimi ve hile tespiti birim testleri (`pytest`).

---

### Faz 2: Webots XOX Sahnesi ve Hibrit Algı Düğümü (OpenCV ArUco + VLM Hakem)
*Amaç: Simülasyona fiziksel 3x3 tahta ile sünger küpleri eklemek; NAO'nun eğik kamera açısını düzeltip 9 kareyi netleştirmek ve VLM ile yüksek doğrulukla tahta durumu + sosyal yorum üretmek.*

#### [NEW] `ros2_ws/src/nao6_xox/worlds/nao_xox_table.wbt`
* Faz 0A'daki temel sahne üzerine robotun önünde **15x15 cm 3x3 ızgara tahtası** (4 köşesinde ArUco marker dokusu) + sağ/sol yanında NAO'nun alacağı yedek küp taşlar için istasyon eklenir.
* Küp şeklinde X (mavi) ve O (kırmızı) 3D bloklar.

#### [NEW] `ros2_ws/src/nao6_xox/nao6_xox/board_warper.py`
* OpenCV `cv2.aruco` kullanarak tahtanın 4 köşe işaretçisini bulur.
* `cv2.getPerspectiveTransform` ve `cv2.warpPerspective` ile tahtayı **kuşbakışı (top-down) 300x300 px** kareye dönüştürür.
* Görüntü üzerine 3x3 ızgara çizgileri ve `1..9` hücre numaralarını basar (VLM'in satır/sütun karıştırmasını önlemek için).

#### [NEW] `ros2_ws/src/nao6_xox/nao6_xox/vlm_providers.py`
* Sağlayıcıdan bağımsız soyut arayüz (`BaseVLMProvider.analyze_board(image_bytes, prompt) -> dict`).
* İlk fazda hızlı deneme ve çıktı gözlemi için bulut API sağlayıcısı (`GeminiVLMProvider` / `OpenAIVLMProvider`); ileride yerel model testleri için `OllamaVLMProvider` eklentisi.

#### [NEW] `ros2_ws/src/nao6_xox/nao6_xox/vlm_referee_node.py`
* ROS 2 Servisi: `/xox/analyze_board` (`Trigger` veya özel `AnalyzeBoard.srv`).
* Düzeltilmiş, numaralı 3x3 görüntüyü seçili `BaseVLMProvider` üzerinden analiz eder ve yapılandırılmış JSON döner:
  ```json
  {
    "cells": ["X", "EMPTY", "O", "..."],
    "anomaly": null,
    "comment": "Güzel hamle ama orta kareyi boş bıraktın!"
  }
  ```
* `board_warper.py` içindeki renk histogramı kontrolüyle (Mavi/Kırmızı piksel oranı) VLM çıktısını çapraz doğrular.
* Otomatik sıra geçişi için ardışık kareler arasında **görüntü stabilizasyonu** (oyuncu eli çekilip tahta 1–1.5 sn sabit kaldıktan sonra okuma) desteği içerir.

#### [NEW] `ros2_ws/src/nao6_xox/tests/test_board_warper.py`
* Eğik açılı örnek tahta görselleriyle ArUco köşe tespiti ve 9 hücre kırpma birim testleri.

---

### Faz 3: Kinematik ve Kol Yörüngeleri (Pick & Place + İşaret Etme)
*Amaç: NAO6'nın tahtadaki 9 kareye diğer taşlara çarpmadan ulaşmasını sağlamak.*

#### [NEW] `ros2_ws/src/nao6_xox/config/board_poses.yaml`
* Robotun oturur pozisyonda **1..9 numaralı kareler** ve **taş istasyonu** için önceden kalibre edilmiş güvenli ara noktaları (*yaklaşma → inme → el aç/kapa → geri çekilme*).
* Sütun bazlı kol ataması:
  * Sol sütun (`1, 4, 7`) → Sol Kol (`LShoulderPitch`, `LShoulderRoll`, `LElbowYaw`, `LElbowRoll`, `LHand`)
  * Sağ sütun (`3, 6, 9`) → Sağ Kol (`RShoulder...`, `RHand`)
  * Orta sütun (`2, 5, 8`) → Uygun kol (varsayılan Sağ Kol)

#### [NEW] `ros2_ws/src/nao6_xox/nao6_xox/motion_controller_node.py`
* ROS 2 Action / Servis:
  * `/xox/point_at_cell(cell_id)` *(Aşama 1: İşaret etme)*
  * `/xox/pick_and_place_cell(cell_id)` *(Aşama 2: İstasyonundan sünger küpü alıp kareye bırakma)*
* Hareket sırasında çarpışmayı önlemek için önce yüksekten yaklaşma (`pre-grasp / pre-place`), sonra dikey inme uygular.

---

### Faz 4: Behavior Tree Orkestrasyonu ve Etkileşim (Oyun Döngüsü)
*Amaç: Tüm oyunu `py_trees` ile deterministik, kesintisiz ve sesli/jestli bir akışa bağlamak.*

```mermaid
stateDiagram-v2
    [*] --> Selamlama_ve_ZorlukSecimi
    Selamlama_ve_ZorlukSecimi --> InsanSirasi_Bekle
    InsanSirasi_Bekle --> TahtayiOku_CV_VLM: "Oynadım / Kafa Dokunuşu"
    TahtayiOku_CV_VLM --> Hile_Hata_Uyarisi: "Geçersiz hamle"
    Hile_Hata_Uyarisi --> InsanSirasi_Bekle
    TahtayiOku_CV_VLM --> OyunBitti_Kutlama: "Kazanan / Berabere"
    TahtayiOku_CV_VLM --> Minimax_HamleSec: "Oyun Devam"
    Minimax_HamleSec --> TasAl_ve_Koy
    TasAl_ve_Koy --> VLM_Yorum_TTS
    VLM_Yorum_TTS --> OyunBitti_Check
    OyunBitti_Check --> OyunBitti_Kutlama: "Bitti"
    OyunBitti_Check --> InsanSirasi_Bekle: "Devam"
```

#### [NEW] `ros2_ws/src/nao6_xox/nao6_xox/bt_game_manager.py`
* `py_trees` ve `py_trees_ros` kullanarak yukarıdaki ağacı çalıştırır.
* TTS düğümüne konuşma metinlerini ve göz LED renklerini (düşünürken mavi, kazanınca yeşil, hata/hilede sarı/kırmızı) gönderir.

---

### Faz 5: Gerçek NAO6 Fiziksel Kalibrasyonu ve Uçtan Uca Teslimat
*Amaç: Faz 0B'de bağlantısı doğrulanan gerçek NAO6 üzerinde, Webots'ta %100 çalışan oyun yazılımını değiştirmeden yalnızca fiziksel tahta ve sünger küp kalibrasyonunu tamamlamak.*

#### [MODIFY] `ros2_ws/src/nao6_xox/config/board_poses.yaml` & `launch/real_nao6_bringup.launch.py`
* Fiziksel 15x15 cm tahta ve 3.5 cm sünger küplerin ezilme payına göre `board_poses.yaml` içindeki `hand_close_angle` ve `z_offset` değerleri ince ayarlanır.
* Gerçek robotta işaret etme (`point_at_cell`) ve taş bırakma (`pick_and_place_cell`) modlarının 9/9 kare başarısı doğrulanır.

---

## Verification Plan

### Automated Tests
* **Faz 1 (Oyun Motoru):** `pytest ros2_ws/src/nao6_xox/tests/test_game_engine.py -v`
  * Minimax'ın `hard` modda hiç yenilmediğini, rakibin 1 hamlelik kazanma tehdidini mutlaka blokladığını ve geçersiz tahta geçişlerini yakaladığını doğrular.
* **Faz 2 (Tahta Perspektif Düzeltme):** `pytest ros2_ws/src/nao6_xox/tests/test_board_warper.py -v`
  * Sentetik ve simülasyondan alınmış eğik kamera karelerinde 4 ArUco işaretçisinin bulunup 9 hücrenin doğru kırpıldığını doğrular.
* **ROS 2 Paket Derleme:** `colcon build --packages-select nao6_xox`

### Manual Verification
1. **Faz 0 Haberleşme Smoke Testi (Webots & Gerçek NAO6):**
   * `ros2 launch nao6_xox sim_bringup.launch.py` ve `ros2 launch nao6_xox real_nao6_bringup.launch.py` başlatıldığında her iki ortamda da aynı topic'ler üzerinden kamera görüntüsü ve eklem durumunun geldiğini, temel hareket/TTS komutunun çalıştığını doğrulayın.
2. **Webots Simülasyon Doğrulaması (Faz 2–4):**
   * `ros2 launch nao6_xox sim_bringup.launch.py` ile `nao_xox_table.wbt` sahnesini başlatın.
   * 9 hücrenin tamamı için robotun uzanma hareketinin masaya veya diğer taşlara çarpmadığını görsel olarak kontrol edin.
   * Baştan sona 3 tam oyun (İnsan kazanır, NAO kazanır, Berabere) ve 1 hile senaryosu (aynı anda 2 taş ekleme) oynayarak BT ve VLM tepkilerini doğrulayın.
3. **Gerçek NAO6 Fiziksel Kalibrasyon Testi (Faz 5):**
   * 15x15 cm baskı tahta + 4 köşe ArUco + 3.5 cm sünger küplerle masa başında oturur pozisyonda önce "işaret et" modunu, ardından her bir hücreye fiziksel taş bırakma başarısını (hedef: 9/9 karede sorunsuz bırakma) test edin.
