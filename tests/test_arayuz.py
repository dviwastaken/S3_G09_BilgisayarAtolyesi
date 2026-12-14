import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from PySide6.QtWidgets import QApplication

import gui
from servisler import Servisler
from veritabani import VeriTabani


@pytest.fixture
def uyg(monkeypatch, tmp_path):
    mesajlar = []
    for ad in ("bilgi", "uyari", "hata"):
        monkeypatch.setattr(gui, ad, lambda b, m, _a=ad: mesajlar.append((_a, b, m)))
    monkeypatch.setattr(gui, "onay", lambda b, m: True)
    monkeypatch.setattr(gui, "AYAR_DOSYASI", tmp_path / "ayar.json")
    gui.uygulama_olustur([])
    db = VeriTabani(":memory:")
    pencere = gui.Uygulama(Servisler(db))
    yield pencere, db, mesajlar
    pencere.close()
    db.kapat()


def doldur(sayfa, **alanlar):
    for anahtar, deger in alanlar.items():
        sayfa.form_yaz(anahtar, deger)


def secenekler(sayfa, anahtar):
    kutu = sayfa.araclar[anahtar]
    # sondaki "+ Yeni ekle" gercek bir secenek degil, onu saymiyoruz
    return [kutu.itemText(i) for i in range(kutu.count())
            if kutu.itemText(i) != gui.YENI_EKLE]


def musteri_ekle(uyg, ad):
    pencere, _, _ = uyg
    sayfa = pencere.sayfalar["Müşteriler"]
    doldur(sayfa, ad_soyad=ad, telefon="", eposta="")
    sayfa.ekle()
    return sayfa


def test_ayni_isimli_musteriler_ayirt_edilir(uyg):
    pencere, db, mesajlar = uyg
    for ad in ("Ali Veli", "Ali Veli", "İsmail Işık"):
        musteri_ekle(uyg, ad)
    pencere.modul_ac("Cihazlar")
    cihaz = pencere.sayfalar["Cihazlar"]
    etiketler = secenekler(cihaz, "musteri_id")
    assert len(set(etiketler)) == 3
    doldur(cihaz, musteri_id=etiketler[1], tur="Laptop", marka="Lenovo",
           model="", seri_no="S1")
    cihaz.ekle()
    assert db.cihaz_listele()[0]["musteri_id"] == 2
    doldur(cihaz, musteri_id="", tur="Laptop", marka="x", model="y", seri_no="")
    cihaz.ekle()
    assert mesajlar[-1][0] == "uyari" and "Müşteri" in mesajlar[-1][2]


def test_arama_turkce_karakterden_bagimsiz(uyg):
    for ad in ("Ali Veli", "İsmail Işık"):
        sayfa = musteri_ekle(uyg, ad)
    sayfa.arama.setText("ismail")
    assert len(sayfa.liste.cocuklar()) == 1
    sayfa.arama.setText("")
    assert len(sayfa.liste.cocuklar()) == 2


def test_parca_girisleri_ve_stok_vurgusu(uyg):
    pencere, db, mesajlar = uyg
    sayfa = pencere.sayfalar["Parça Stoğu"]
    doldur(sayfa, ad="RAM 8GB", birim_fiyat="450,50", stok="5")
    sayfa.ekle()
    assert db.parca_getir(1)["birim_fiyat"] == 450.5
    doldur(sayfa, ad="SSD", birim_fiyat="abc", stok="1")
    sayfa.ekle()
    assert mesajlar[-1][0] == "uyari" and "Birim fiyat" in mesajlar[-1][2]
    doldur(sayfa, ad="SSD", birim_fiyat="-5", stok="1")
    sayfa.ekle()
    assert mesajlar[-1][0] == "uyari" and "negatif" in mesajlar[-1][2]
    doldur(sayfa, ad="Pil", birim_fiyat="1.250,00", stok="2")
    sayfa.ekle()
    assert db.parca_getir(2)["birim_fiyat"] == 1250.0
    assert sayfa.liste.etiketli("az")


def test_is_emri_kalemleri_durum_ve_filtre(uyg):
    pencere, db, mesajlar = uyg
    musteri = db.musteri_ekle("Ayşe Yılmaz", "", "")
    db.cihaz_ekle(musteri, "Laptop", "Lenovo", "T14", "")
    db.parca_ekle("RAM 8GB", 450.5, 8)
    pencere.modul_ac("İş Emirleri")
    ie = pencere.sayfalar["İş Emirleri"]
    doldur(ie, cihaz_id=secenekler(ie, "cihaz_id")[0], durum="Bekliyor",
           aciklama="Açılmıyor", iscilik_ucreti="200")
    ie.ekle()
    assert db.is_emri_getir(1)["iscilik_ucreti"] == 200.0

    ie.liste.sec("1")
    assert ie.secili_id == 1
    ie.parca_kutu.setCurrentIndex(0)
    ie.adet_girisi.setText("2")
    ie.parca_ekle()
    ie.adet_girisi.setText("3")
    ie.parca_ekle()
    assert db.is_emri_parca_getir(1, 1)["adet"] == 5

    ie.kalem_sec(1)
    assert ie.adet_girisi.text() == "5"
    ie.adet_girisi.setText("2")
    ie.adet_ayarla()
    assert db.is_emri_parca_getir(1, 1)["adet"] == 2
    ie.adet_girisi.setText("0")
    ie.adet_ayarla()
    assert mesajlar[-1][0] == "uyari" and "sıfırdan büyük" in mesajlar[-1][2]
    assert db.parca_getir(1)["stok"] == 6  # 8 - 2

    ie.durum_ilerlet()
    assert db.is_emri_getir(1)["durum"] == "İşlemde"
    # 200 TL iscilik + 2 adet x 450,50 TL parca
    assert ie.maliyet_etiketi.text() == gui.tl(1101)

    ie.kalem_sec(1)
    ie.parca_cikar()
    assert db.is_emri_parca_getir(1, 1) is None
    assert db.parca_getir(1)["stok"] == 8  # kalem cikinca stok geri geldi

    ie.durum_filtre.setCurrentText("Bekliyor")
    assert len(ie.liste.cocuklar()) == 0
    ie.durum_filtre.setCurrentText("İşlemde")
    assert len(ie.liste.cocuklar()) == 1
    ie.durum_filtre.setCurrentText("Tümü")
    assert len(ie.liste.cocuklar()) == 1


def test_baglantili_kayit_silinemez(uyg):
    pencere, db, mesajlar = uyg
    musteri = db.musteri_ekle("Ayşe Yılmaz", "", "")
    db.cihaz_ekle(musteri, "Laptop", "Lenovo", "T14", "")
    pencere.modul_ac("Müşteriler")
    sayfa = pencere.sayfalar["Müşteriler"]
    sayfa.liste.sec("1")
    sayfa.sil()
    assert mesajlar[-1][0] == "uyari" and "cihazı var" in mesajlar[-1][2]
    assert db.musteri_getir(1) is not None


def test_koyu_mod_degisir_ve_kaydedilir(uyg):
    pencere, _, _ = uyg
    pencere.koyu_kutusu.setChecked(True)
    assert pencere.koyu and gui.ayar_oku()
    assert gui.palet(True)["zemin"] in QApplication.instance().styleSheet()
    pencere.koyu_kutusu.setChecked(False)
    assert not pencere.koyu and not gui.ayar_oku()
    assert gui.palet(False)["metin"] in QApplication.instance().styleSheet()


def test_yeni_ekle_secenegi_en_sonda_ve_ilgili_sekmeye_gider(uyg):
    pencere, db, _ = uyg
    pencere.modul_ac("Cihazlar")
    cihaz = pencere.sayfalar["Cihazlar"]
    kutu = cihaz.araclar["musteri_id"]
    # liste bos olsa bile secenek orada
    assert kutu.count() == 1 and kutu.itemText(0) == gui.YENI_EKLE
    kutu.activated.emit(0)
    assert pencere.aktif == "Müşteriler"
    assert kutu.currentIndex() == -1


def test_is_emri_cihaz_ve_parca_kutusunda_yeni_ekle_var(uyg):
    pencere, db, _ = uyg
    pencere.modul_ac("İş Emirleri")
    ie = pencere.sayfalar["İş Emirleri"]
    cihaz_kutusu = ie.araclar["cihaz_id"]
    assert cihaz_kutusu.itemText(cihaz_kutusu.count() - 1) == gui.YENI_EKLE
    cihaz_kutusu.activated.emit(cihaz_kutusu.count() - 1)
    assert pencere.aktif == "Cihazlar"
    pencere.modul_ac("İş Emirleri")
    parca_kutusu = ie.parca_kutu
    assert parca_kutusu.itemText(parca_kutusu.count() - 1) == gui.YENI_EKLE
    parca_kutusu.activated.emit(parca_kutusu.count() - 1)
    assert pencere.aktif == "Parça Stoğu"


def test_yeni_ekle_secenegi_kayit_olarak_kaydedilmez(uyg):
    pencere, db, mesajlar = uyg
    musteri_ekle(uyg, "Ali Veli")
    pencere.modul_ac("Cihazlar")
    cihaz = pencere.sayfalar["Cihazlar"]
    doldur(cihaz, musteri_id=gui.YENI_EKLE, tur="Laptop", marka="x",
           model="y", seri_no="")
    cihaz.ekle()
    assert mesajlar[-1][0] == "uyari" and "Müşteri" in mesajlar[-1][2]
    assert db.cihaz_listele() == []


def test_baslik_turkce_kucuk_harf(uyg):
    pencere, _, _ = uyg
    pencere.modul_ac("İş Emirleri")
    assert pencere.sayfalar["İş Emirleri"].baslik_etiketi.text() == "Yeni iş emri"
    assert gui.kucuk_harf("İŞ EMRİ I") == "iş emri ı"


def test_ayni_is_emri_iki_kez_eklenemez(uyg):
    pencere, db, mesajlar = uyg
    musteri = db.musteri_ekle("Ayşe Yılmaz", "", "")
    db.cihaz_ekle(musteri, "Laptop", "Lenovo", "T14", "")
    pencere.modul_ac("İş Emirleri")
    ie = pencere.sayfalar["İş Emirleri"]
    for _ in range(2):
        doldur(ie, cihaz_id=secenekler(ie, "cihaz_id")[0], durum="Bekliyor",
               aciklama=" Açılmıyor ", iscilik_ucreti="200")
        ie.ekle()
    assert len(db.is_emri_listele()) == 1
    assert mesajlar[-1][0] == "uyari" and "zaten var" in mesajlar[-1][2]


def test_teslim_edilmis_is_emrinin_aynisi_tekrar_acilabilir(uyg):
    pencere, db, _ = uyg
    musteri = db.musteri_ekle("Ayşe Yılmaz", "", "")
    cihaz = db.cihaz_ekle(musteri, "Laptop", "Lenovo", "T14", "")
    db.is_emri_ekle(cihaz, "Açılmıyor", "Teslim edildi", 100)
    pencere.servisler.is_emri.ekle(cihaz_id=cihaz, aciklama="Açılmıyor",
                                   durum="Bekliyor", iscilik_ucreti=100)
    assert len(db.is_emri_listele()) == 2


def test_toplam_maliyet_iscilik_ve_parcalar(uyg):
    pencere, db, _ = uyg
    musteri = db.musteri_ekle("Ayşe Yılmaz", "", "")
    cihaz = db.cihaz_ekle(musteri, "Laptop", "Lenovo", "T14", "")
    is_emri = db.is_emri_ekle(cihaz, "x", "Bekliyor", 150)
    ram = db.parca_ekle("RAM", 450.5, 10)
    ssd = db.parca_ekle("SSD", 600, 10)
    servis = pencere.servisler.is_emri
    assert servis.toplam_maliyet(is_emri) == 150
    servis.parca_ekle(is_emri, ram, 2)
    servis.parca_ekle(is_emri, ssd, 1)
    assert servis.toplam_maliyet(is_emri) == 150 + 2 * 450.5 + 600


def test_giris_kutularinda_karakter_limiti_var(uyg):
    pencere, _, _ = uyg
    musteri = pencere.sayfalar["Müşteriler"]
    assert musteri.araclar["telefon"].maxLength() == 18
    assert musteri.araclar["eposta"].maxLength() == 100
    assert musteri.araclar["ad_soyad"].maxLength() == 60
    musteri.form_yaz("eposta", "a" * 150)
    assert len(musteri.form_oku("eposta")) == 100
    assert musteri.araclar["telefon"].validator().validate("0555 abc", 0)[0]         != musteri.araclar["telefon"].validator().validate("0555 111", 0)[0]
    assert pencere.sayfalar["Parça Stoğu"].araclar["stok"].maxLength() == 9
    assert pencere.sayfalar["Cihazlar"].araclar["marka"].maxLength() == 100


def test_uctan_uca_senaryo(uyg):
    pencere, db, mesajlar = uyg
    sayfalar = pencere.sayfalar

    # musteri: gecersiz telefon reddedilir
    pencere.modul_ac("Müşteriler")
    m = sayfalar["Müşteriler"]
    doldur(m, ad_soyad="Ali Veli", telefon="123", eposta="")
    m.ekle()
    assert mesajlar[-1][0] == "uyari" and db.musteri_listele() == []
    doldur(m, ad_soyad="Ali Veli", telefon="05551112233", eposta="")
    m.ekle()
    assert len(db.musteri_listele()) == 1

    # cihaz: marka+model bos reddedilir
    pencere.modul_ac("Cihazlar")
    c = sayfalar["Cihazlar"]
    doldur(c, musteri_id=secenekler(c, "musteri_id")[0], tur="Laptop",
           marka="", model="", seri_no="")
    c.ekle()
    assert mesajlar[-1][0] == "uyari" and db.cihaz_listele() == []
    doldur(c, musteri_id=secenekler(c, "musteri_id")[0], tur="Laptop",
           marka="Lenovo", model="T14", seri_no="")
    c.ekle()
    assert len(db.cihaz_listele()) == 1

    # parca
    pencere.modul_ac("Parça Stoğu")
    p = sayfalar["Parça Stoğu"]
    doldur(p, ad="RAM 8GB", birim_fiyat="450,50", stok="5")
    p.ekle()
    assert db.parca_getir(1)["stok"] == 5

    # is emri: 2 RAM -> stok 3, toplam 1.101,00 TL
    pencere.modul_ac("İş Emirleri")
    ie = sayfalar["İş Emirleri"]
    doldur(ie, cihaz_id=secenekler(ie, "cihaz_id")[0], durum="Bekliyor",
           aciklama="Yavaş", iscilik_ucreti="200")
    ie.ekle()
    ie.liste.sec("1")
    ie.parca_kutu.setCurrentIndex(0)
    ie.adet_girisi.setText("2")
    ie.parca_ekle()
    assert db.parca_getir(1)["stok"] == 3
    assert ie.maliyet_etiketi.text() == "1.101,00 TL"

    # 4 RAM daha: stok yetersiz, hicbir sey degismez
    ie.adet_girisi.setText("4")
    ie.parca_ekle()
    assert mesajlar[-1][0] == "uyari" and "stok yetersiz" in mesajlar[-1][2]
    assert db.parca_getir(1)["stok"] == 3
    assert db.is_emri_parca_getir(1, 1)["adet"] == 2

    # kalemi cikar: stok geri artar
    ie.kalem_sec(1)
    ie.parca_cikar()
    assert db.parca_getir(1)["stok"] == 5
    ie.parca_kutu.setCurrentIndex(0)
    ie.adet_girisi.setText("2")
    ie.parca_ekle()

    # Bekliyor -> Isleme -> Tamamlandi -> Teslim edildi
    for beklenen in ("İşlemde", "Tamamlandı", "Teslim edildi"):
        ie.durum_ilerlet()
        assert db.is_emri_getir(1)["durum"] == beklenen
    ie.durum_ilerlet()  # teslim edilmisten ileri gidilemez
    assert mesajlar[-1][0] == "uyari"

    # teslimden sonra parca eklenemez
    ie.parca_kutu.setCurrentIndex(0)
    ie.adet_girisi.setText("1")
    ie.parca_ekle()
    assert mesajlar[-1][0] == "uyari" and "değişiklik yapılamaz" in mesajlar[-1][2]
    assert db.parca_getir(1)["stok"] == 3

    # cihazi olan musteri silinemez
    pencere.modul_ac("Müşteriler")
    m.liste.sec("1")
    m.sil()
    assert mesajlar[-1][0] == "uyari" and "cihazı var" in mesajlar[-1][2]
    assert db.musteri_getir(1) is not None
