import sqlite3
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from cihaz import Cihaz, Diger, Laptop, Masaustu, cihaz_olustur  # noqa: E402
from hatalar import DogrulamaHatasi  # noqa: E402
from kisi import Kisi, Musteri  # noqa: E402
from servisler import Servisler  # noqa: E402
from veritabani import VeriTabani  # noqa: E402


@pytest.fixture
def servisler():
    db = VeriTabani(":memory:")
    yield Servisler(db)
    db.kapat()


@pytest.fixture
def musteri_id(servisler):
    return servisler.musteri.ekle(ad_soyad="Ali Veli", telefon="", eposta="")


# Kisi ve Musteri testleri (K1-K3)

def test_kisi_dogrudan_orneklenemez():
    with pytest.raises(TypeError):
        Kisi("Ali Veli")


def test_k1_ad_soyad_gecerli_kirpilir():
    assert Musteri("  Ali Veli ").ad_soyad == "Ali Veli"


@pytest.mark.parametrize("deger", ["", "   ", None])
def test_k1_ad_soyad_gecersiz(deger):
    with pytest.raises(DogrulamaHatasi):
        Musteri(deger)


def test_k1_setter_da_dogrular():
    m = Musteri("Ali Veli")
    with pytest.raises(DogrulamaHatasi):
        m.ad_soyad = ""
    assert m.ad_soyad == "Ali Veli"


@pytest.mark.parametrize("deger", ["", "5551112233", "0555 111 22 33", "+90 (555) 111-2233"])
def test_k2_telefon_gecerli(deger):
    assert Musteri("A", telefon=deger).telefon == deger.strip()


@pytest.mark.parametrize("deger", ["abc", "123", "555111223344556"])
def test_k2_telefon_gecersiz(deger):
    with pytest.raises(DogrulamaHatasi):
        Musteri("A", telefon=deger)


@pytest.mark.parametrize("deger", ["", "ali@x.com"])
def test_k3_eposta_gecerli(deger):
    assert Musteri("A", eposta=deger).eposta == deger


@pytest.mark.parametrize("deger", ["ali", "ali@", "@x.com", "ali@x", "a li@x.com"])
def test_k3_eposta_gecersiz(deger):
    with pytest.raises(DogrulamaHatasi):
        Musteri("A", eposta=deger)


def test_musteri_str():
    assert str(Musteri("Ali Veli")) == "Ali Veli"
    assert str(Musteri("Ali Veli", id=3)) == "#3 Ali Veli"


# Cihaz testleri (K4-K6) ve alt siniflar

def test_cihaz_dogrudan_orneklenemez():
    with pytest.raises(TypeError):
        Cihaz(1)


def test_cihaz_alt_siniflari_tur_ve_bakim_notu():
    cihazlar = [Masaustu(1), Laptop(1), Diger(1)]
    assert [c.tur for c in cihazlar] == ["Masaüstü", "Laptop", "Diğer"]
    notlar = [c.bakim_notu() for c in cihazlar]
    assert all(notlar) and len(set(notlar)) == 3
    assert all(isinstance(c, Cihaz) for c in cihazlar)


def test_k4_musteri_id_gecerli():
    assert Laptop(7).musteri_id == 7


@pytest.mark.parametrize("deger", [0, -1, None, "1", 1.5, True])
def test_k4_musteri_id_gecersiz(deger):
    with pytest.raises(DogrulamaHatasi):
        Laptop(deger)


def test_k5_marka_model_gecerli_ve_bos_serbest():
    c = Laptop(1, marka=" Lenovo ", model="")
    assert (c.marka, c.model) == ("Lenovo", "")


@pytest.mark.parametrize("alan", ["marka", "model"])
def test_k5_marka_model_cok_uzun(alan):
    with pytest.raises(DogrulamaHatasi):
        Laptop(1, **{alan: "x" * 101})


def test_k6_seri_no_gecerli():
    assert Masaustu(1, seri_no="SN-123/A").seri_no == "SN-123/A"
    assert Masaustu(1, seri_no="").seri_no == ""


def test_k6_seri_no_bosluk_icermez():
    with pytest.raises(DogrulamaHatasi):
        Masaustu(1, seri_no="SN 123")


def test_cihaz_setter_da_dogrular():
    c = Laptop(1, marka="HP")
    with pytest.raises(DogrulamaHatasi):
        c.marka = "x" * 101
    assert c.marka == "HP"


def test_cihaz_olustur_turu_dogru_sinifa_esler():
    assert isinstance(cihaz_olustur("Masaüstü", musteri_id=1), Masaustu)
    assert isinstance(cihaz_olustur("Laptop", musteri_id=1), Laptop)
    assert isinstance(cihaz_olustur("Diğer", musteri_id=1), Diger)


def test_cihaz_olustur_gecersiz_tur():
    with pytest.raises(DogrulamaHatasi):
        cihaz_olustur("Tablet", musteri_id=1)


# Servis testleri

def test_musteri_servisi_ekle_listele_guncelle_sil(servisler):
    s = servisler.musteri
    id_ = s.ekle(ad_soyad=" Ayşe Yılmaz ", telefon="5551112233", eposta="a@x.com")
    assert [m["ad_soyad"] for m in s.listele()] == ["Ayşe Yılmaz"]
    s.guncelle(id_, ad_soyad="Ayşe Kaya", telefon="", eposta="")
    assert s.listele()[0]["ad_soyad"] == "Ayşe Kaya"
    assert [str(m) for m in s.nesneler()] == [f"#{id_} Ayşe Kaya"]
    s.sil(id_)
    assert s.listele() == []


def test_musteri_servisi_gecersiz_girdi_kaydetmez(servisler):
    s = servisler.musteri
    with pytest.raises(DogrulamaHatasi):
        s.ekle(ad_soyad="", telefon="", eposta="")
    with pytest.raises(DogrulamaHatasi):
        s.ekle(ad_soyad="Ali", telefon="abc", eposta="")
    assert s.listele() == []
    id_ = s.ekle(ad_soyad="Ali", telefon="", eposta="")
    with pytest.raises(DogrulamaHatasi):
        s.guncelle(id_, ad_soyad="Ali", telefon="", eposta="bozuk")
    assert s.listele()[0]["eposta"] == ""


def test_cihaz_servisi_ekle_listele_guncelle_sil(servisler, musteri_id):
    s = servisler.cihaz
    id_ = s.ekle(musteri_id=musteri_id, tur="Laptop", marka="Lenovo",
                 model="T14", seri_no="SN1")
    satir = s.listele()[0]
    assert (satir["tur"], satir["marka"], satir["musteri"]) == ("Laptop", "Lenovo", "Ali Veli")
    nesne = s.nesneler()[0]
    assert isinstance(nesne, Laptop) and nesne.id == id_
    s.guncelle(id_, musteri_id=musteri_id, tur="Masaüstü", marka="Dell",
               model="", seri_no="")
    assert isinstance(s.nesneler()[0], Masaustu)
    s.sil(id_)
    assert s.listele() == []


def test_cihaz_servisi_gecersiz_girdi(servisler, musteri_id):
    s = servisler.cihaz
    with pytest.raises(DogrulamaHatasi):
        s.ekle(musteri_id=musteri_id, tur="Tablet", marka="HP", model="X", seri_no="")
    with pytest.raises(DogrulamaHatasi):
        s.ekle(musteri_id=musteri_id, tur="Laptop", marka="HP", model="X", seri_no="a b")
    with pytest.raises(DogrulamaHatasi):
        s.ekle(musteri_id=0, tur="Laptop", marka="HP", model="X", seri_no="")
    assert s.listele() == []


def test_cihaz_marka_ve_model_birlikte_bos_olamaz(servisler, musteri_id):
    s = servisler.cihaz
    with pytest.raises(DogrulamaHatasi, match="Marka veya model"):
        s.ekle(musteri_id=musteri_id, tur="Laptop", marka="  ", model="", seri_no="")
    s.ekle(musteri_id=musteri_id, tur="Laptop", marka="Lenovo", model="", seri_no="")
    s.ekle(musteri_id=musteri_id, tur="Laptop", marka="", model="T14", seri_no="")
    with pytest.raises(DogrulamaHatasi, match="Marka veya model"):
        s.guncelle(1, musteri_id=musteri_id, tur="Laptop", marka="", model="", seri_no="")
    assert len(s.listele()) == 2


def test_cihazi_olan_musteri_silinemez(servisler, musteri_id):
    servisler.cihaz.ekle(musteri_id=musteri_id, tur="Laptop", marka="HP",
                         model="X", seri_no="")
    with pytest.raises(DogrulamaHatasi, match="cihazı var"):
        servisler.musteri.sil(musteri_id)
    assert len(servisler.musteri.listele()) == 1


def test_cihaz_servisi_olmayan_musteri_veritabani_reddeder(servisler):
    with pytest.raises(sqlite3.IntegrityError):
        servisler.cihaz.ekle(musteri_id=999, tur="Laptop", marka="HP", model="X", seri_no="")


def test_kisi_uzunluk_sinirlari():
    with pytest.raises(DogrulamaHatasi):
        Musteri("A" * 61)
    with pytest.raises(DogrulamaHatasi):
        Musteri("A", eposta="a" * 95 + "@x.com")
    with pytest.raises(DogrulamaHatasi):
        Musteri("A", telefon="1" * 19)
    assert Musteri("A" * 60).ad_soyad == "A" * 60


# Cakisan (tekrarlanan) veri testleri

def test_ayni_telefon_iki_musteriye_verilemez(servisler):
    s = servisler.musteri
    s.ekle(ad_soyad="Ali", telefon="0555 111 22 33", eposta="")
    with pytest.raises(DogrulamaHatasi):
        s.ekle(ad_soyad="Veli", telefon="5551112233", eposta="")  # basinda 0 yok ama ayni numara
    assert len(s.listele()) == 1


def test_ayni_eposta_buyuk_kucuk_harf_fark_etmez(servisler):
    s = servisler.musteri
    s.ekle(ad_soyad="Ali", telefon="", eposta="ali@x.com")
    with pytest.raises(DogrulamaHatasi):
        s.ekle(ad_soyad="Veli", telefon="", eposta="ALI@x.com")


def test_bos_telefon_ve_eposta_cakisma_sayilmaz(servisler):
    s = servisler.musteri
    s.ekle(ad_soyad="Ali", telefon="", eposta="")
    s.ekle(ad_soyad="Ali", telefon="", eposta="")
    assert len(s.listele()) == 2


def test_musteri_guncellerken_kendi_bilgisiyle_cakismaz(servisler):
    s = servisler.musteri
    id_ = s.ekle(ad_soyad="Ali", telefon="5551112233", eposta="a@x.com")
    s.guncelle(id_, ad_soyad="Ali Veli", telefon="5551112233", eposta="a@x.com")
    diger = s.ekle(ad_soyad="Veli", telefon="5554445566", eposta="")
    with pytest.raises(DogrulamaHatasi):
        s.guncelle(diger, ad_soyad="Veli", telefon="5551112233", eposta="")


def test_ayni_seri_no_iki_cihaza_verilemez(servisler, musteri_id):
    s = servisler.cihaz
    s.ekle(musteri_id=musteri_id, tur="Laptop", marka="HP", model="X", seri_no="SN1")
    with pytest.raises(DogrulamaHatasi):
        s.ekle(musteri_id=musteri_id, tur="Masaüstü", marka="HP", model="X", seri_no="sn1")
    # seri no bos olan cihazlar birbiriyle cakismaz
    s.ekle(musteri_id=musteri_id, tur="Laptop", marka="HP", model="X", seri_no="")
    s.ekle(musteri_id=musteri_id, tur="Laptop", marka="HP", model="X", seri_no="")
    assert len(s.listele()) == 3


def test_cihaz_guncellerken_seri_no_cakismasi(servisler, musteri_id):
    s = servisler.cihaz
    a = s.ekle(musteri_id=musteri_id, tur="Laptop", marka="HP", model="X", seri_no="SN1")
    b = s.ekle(musteri_id=musteri_id, tur="Laptop", marka="HP", model="X", seri_no="SN2")
    s.guncelle(a, musteri_id=musteri_id, tur="Laptop", marka="HP", model="", seri_no="SN1")
    with pytest.raises(DogrulamaHatasi):
        s.guncelle(b, musteri_id=musteri_id, tur="Laptop", marka="HP", model="X", seri_no="SN1")


def test_ayni_isimli_parca_iki_kez_eklenemez(servisler):
    s = servisler.parca
    id_ = s.ekle(ad="RAM 8GB", birim_fiyat=450, stok=5)
    with pytest.raises(DogrulamaHatasi):
        s.ekle(ad=" ram 8gb ", birim_fiyat=400, stok=1)
    s.guncelle(id_, ad="RAM 8GB", birim_fiyat=500, stok=4)  # kendi adiyla cakismaz


def test_is_emri_guncellerken_baska_isle_cakisma(servisler, musteri_id):
    cihaz = servisler.cihaz.ekle(musteri_id=musteri_id, tur="Laptop", marka="HP",
                                 model="X", seri_no="")
    s = servisler.is_emri
    a = s.ekle(cihaz_id=cihaz, aciklama="Açılmıyor", durum="Bekliyor", iscilik_ucreti=0)
    b = s.ekle(cihaz_id=cihaz, aciklama="Ekran kırık", durum="Bekliyor", iscilik_ucreti=0)
    s.guncelle(a, cihaz_id=cihaz, aciklama="Açılmıyor", durum="İşlemde", iscilik_ucreti=50)
    with pytest.raises(DogrulamaHatasi):
        s.guncelle(b, cihaz_id=cihaz, aciklama="Açılmıyor", durum="Bekliyor", iscilik_ucreti=0)
