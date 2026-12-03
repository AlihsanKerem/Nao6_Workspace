# -*- coding: utf-8 -*-
"""
NAO6 Batarya ve Donanim Hata Tespit Araci (Battery & Diagnosis Tool)

Kullanim:
    nao_python.bat battery_diag.py --ip 192.168.1.XX
    nao_python.bat battery_diag.py --ip 192.168.1.XX --port 9559
    nao_python.bat battery_diag.py --ip 192.168.1.XX --watch
    nao_python.bat battery_diag.py                      (config.json 'real' ayarini kullanir)
    nao_python.bat battery_diag.py --sim                (Choregraphe simulasyonunda test)
"""
from __future__ import print_function
import argparse
import time
import sys
import qi
import core.connection as cc


MEMORY_KEYS = [
    ("Batarya Yuzdesi (Sensor)", "Device/SubDeviceList/Battery/Charge/Sensor/Value"),
    ("Batarya Akimi (A)", "Device/SubDeviceList/Battery/Current/Sensor/Value"),
    ("Batarya Sicakligi (C)", "Device/SubDeviceList/Battery/Temperature/Sensor/Value"),
    ("Batarya Durum Kodu", "Device/SubDeviceList/Battery/Charge/Sensor/Status"),
    ("Sarj Kablosu Takili mi", "BatteryPowerPluggedChanged"),
    ("Sarj Oluyor mu", "BatteryChargingFlagChanged"),
    ("Tam Doldu mu", "BatteryFullChargedFlagChanged"),
    ("Batarya Baglanti Koptu", "BatteryDisconnectionDetected"),
    ("Batarya Takili Degil", "BatteryNotPluggedIn"),
    ("Dusuk Batarya", "BatteryLowDetected"),
    ("Bosalmak Uzere", "BatteryNearlyEmptyAlarm"),
    ("Batarya Bos", "BatteryEmpty"),
]

DIAGNOSIS_LEVELS = {
    0: "OK (Sorun Yok)",
    1: "UYARI (Warning)",
    2: "HATA / KRITIK (Error)",
}


def connect_session(args):
    """Belirtilen IP/port veya config.json uzerinden NAOqi oturumu acar."""
    if args.ip:
        url = "tcp://{}:{}".format(args.ip, args.port)
        print("[Baglanti] {} adresine baglaniliyor...".format(url))
        session = qi.Session()
        session.connect(url)
        print("[Baglanti] Basarili!")
        return session

    mode = "simulation" if args.sim else "real"
    conn = cc.RobotConnection(mode=mode)
    return conn.connect()


def safe_service(session, name):
    try:
        return session.service(name)
    except Exception as e:
        print("  [!] {} servisi alinamadi: {}".format(name, e))
        return None


def print_battery_status(session):
    print("\n" + "=" * 60)
    print("  1. BATARYA VE SENSOR DURUMU")
    print("=" * 60)

    al_battery = safe_service(session, "ALBattery")
    if al_battery:
        try:
            print("  ALBattery.getBatteryCharge() : %{}".format(al_battery.getBatteryCharge()))
        except Exception as e:
            print("  ALBattery.getBatteryCharge() : Hata ({})".format(e))

    al_memory = safe_service(session, "ALMemory")
    if al_memory:
        for label, key in MEMORY_KEYS:
            try:
                val = al_memory.getData(key)
                print("  {:<28} : {}".format(label, val))
            except Exception:
                print("  {:<28} : (Okunamadi / Yok)".format(label))


def print_notifications(session):
    print("\n" + "=" * 60)
    print("  2. SISTEM BILDIRIMLERI VE HATA KODLARI (ALNotificationManager)")
    print("=" * 60)

    notif_mgr = safe_service(session, "ALNotificationManager")
    if not notif_mgr:
        return

    try:
        notifications = notif_mgr.notifications()
        if not notifications:
            print("  Aktif sistem bildirimi/hatasi yok.")
            return

        for item in notifications:
            info = dict(item) if isinstance(item, (list, tuple)) else item
            if isinstance(info, dict):
                nid = info.get("id", "?")
                sev = info.get("severity", "?")
                msg = info.get("message", "")
                print("  [ID: {} | Seviye: {}] {}".format(nid, sev, msg))
            else:
                print("  {}".format(item))
    except Exception as e:
        print("  Bildirimler okunamadi: {}".format(e))


def print_diagnosis(session):
    print("\n" + "=" * 60)
    print("  3. DONANIM TESHISI (ALDiagnosis)")
    print("=" * 60)

    diag = safe_service(session, "ALDiagnosis")
    if not diag:
        return

    for label, method_name in [("Pasif Teshis", "getPassiveDiagnosis"),
                               ("Aktif Teshis", "getActiveDiagnosis")]:
        try:
            res = getattr(diag, method_name)()
            if isinstance(res, (list, tuple)) and len(res) >= 2:
                level = res[0]
                devices = res[1]
                level_str = DIAGNOSIS_LEVELS.get(level, str(level))
                print("  {} : {} | Etkilenen birimler: {}".format(
                    label, level_str, devices if devices else "Yok"))
            else:
                print("  {} : {}".format(label, res))
        except Exception as e:
            print("  {} : Okunamadi ({})".format(label, e))


def run_once(session):
    print_battery_status(session)
    print_notifications(session)
    print_diagnosis(session)
    print("=" * 60 + "\n")


def main():
    parser = argparse.ArgumentParser(description="NAO6 Batarya ve Hata Tespit Araci")
    parser.add_argument("--ip", help="Robotun IP adresi (orn. 192.168.1.45)")
    parser.add_argument("--port", type=int, default=9559, help="NAOqi portu (varsayilan: 9559)")
    parser.add_argument("--sim", action="store_true", help="Gercek robot yerine Choregraphe simulasyonuna baglan")
    parser.add_argument("--watch", action="store_true", help="2 saniyede bir canli izle (Ctrl+C ile cikis)")
    args = parser.parse_args()

    try:
        session = connect_session(args)
    except Exception as e:
        print("\n[HATA] Robota baglanilamadi: {}".format(e))
        print("Kontrol edin:")
        print("  1. Robot acik mi ve bilgisayarla ayni agda mi?")
        print("  2. Gogus tusuna 1 kez basip robotun IP adresini dogrulayin.")
        print("  3. Ornek kullanim: nao_python.bat battery_diag.py --ip <ROBOT_IP>")
        sys.exit(1)

    if not args.watch:
        run_once(session)
        return

    print("[Izleme Modu] Her 2 saniyede bir guncelleniyor. Cikmak icin Ctrl+C...")
    try:
        while True:
            run_once(session)
            time.sleep(2.0)
    except KeyboardInterrupt:
        print("\nIzleme durduruldu.")


if __name__ == "__main__":
    main()
