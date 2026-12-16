import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hatalar import DogrulamaHatasi, GecersizDurumGecisiHatasi  # noqa: E402
from is_emri import IsEmri  # noqa: E402


# IsEmri testleri (K12-K15)

def test_k12_iscilik_ucreti_gecerli():
    assert IsEmri(1, iscilik_ucreti=0).iscilik_ucreti == 0
    assert IsEmri(1, iscilik_ucreti=250.5).iscilik_ucreti == 250.5


def test_k12_iscilik_ucreti_negatif():
    with pytest.raises(DogrulamaHatasi):
        IsEmri(1, iscilik_ucreti=-1)


def test_k13_durum_sirayla_ilerler():
    is_emri = IsEmri(1)
    is_emri.durum_ilerlet()
    assert is_emri.durum == "İşlemde"
    is_emri.durum_ilerlet()
    assert is_emri.durum == "Tamamlandı"
    is_emri.durum_ilerlet()
    assert is_emri.durum == "Teslim edildi"


def test_k13_son_durumdan_ileri_gidilemez():
    is_emri = IsEmri(1, durum="Teslim edildi")
    with pytest.raises(GecersizDurumGecisiHatasi):
        is_emri.durum_ilerlet()
    assert is_emri.durum == "Teslim edildi"


def test_k14_teslim_edilmeyen_is_emri_kilitli_degil():
    for durum in ("Bekliyor", "İşlemde", "Tamamlandı"):
        IsEmri(1, durum=durum).kilit_kontrol()


def test_k14_teslim_edilen_is_emri_kilitli():
    is_emri = IsEmri(1, durum="Teslim edildi")
    with pytest.raises(DogrulamaHatasi):
        is_emri.kilit_kontrol()


def test_k11_kalem_ekle_gecerli_adet():
    is_emri = IsEmri(1)
    is_emri.kalem_ekle(1, 2, 450.5)
    assert is_emri.kalemler == [{"parca_id": 1, "adet": 2, "birim_fiyat": 450.5}]


def test_k11_ayni_parca_eklenince_adet_toplanir():
    is_emri = IsEmri(1)
    is_emri.kalem_ekle(1, 2, 450.5)
    is_emri.kalem_ekle(1, 3, 450.5)
    assert len(is_emri.kalemler) == 1
    assert is_emri.kalemler[0]["adet"] == 5


@pytest.mark.parametrize("adet", [0, -1, 2.5, True, "2", None])
def test_k11_kalem_ekle_gecersiz_adet(adet):
    is_emri = IsEmri(1)
    with pytest.raises(DogrulamaHatasi):
        is_emri.kalem_ekle(1, adet, 450.5)
    assert is_emri.kalemler == []


def test_kalem_cikar_parcayi_listeden_siler():
    is_emri = IsEmri(1)
    is_emri.kalem_ekle(1, 2, 450.5)
    is_emri.kalem_ekle(2, 1, 600)
    is_emri.kalem_cikar(1)
    assert is_emri.kalemler == [{"parca_id": 2, "adet": 1, "birim_fiyat": 600}]


def test_kalem_cikar_listede_olmayan_parca():
    is_emri = IsEmri(1)
    is_emri.kalem_ekle(1, 2, 450.5)
    with pytest.raises(DogrulamaHatasi):
        is_emri.kalem_cikar(99)
    assert len(is_emri.kalemler) == 1


def test_k15_toplam_maliyet_elle_hesap():
    is_emri = IsEmri(1, iscilik_ucreti=200)
    is_emri.kalem_ekle(1, 2, 450.5)
    is_emri.kalem_ekle(2, 1, 600)
    # 200 iscilik + 2 x 450.5 + 1 x 600 = 1701
    assert is_emri.toplam_maliyet() == 1701.0


def test_k15_kalem_yokken_maliyet_iscilik_kadar():
    assert IsEmri(1, iscilik_ucreti=200).toplam_maliyet() == 200


def test_k15_kalem_cikarinca_maliyet_duser():
    is_emri = IsEmri(1, iscilik_ucreti=200)
    is_emri.kalem_ekle(1, 2, 450.5)
    is_emri.kalem_ekle(2, 1, 600)
    is_emri.kalem_cikar(2)
    # 200 iscilik + 2 x 450.5 = 1101
    assert is_emri.toplam_maliyet() == 1101.0


def test_k15_teslim_edilen_is_emrinin_maliyeti_hesaplanir():
    is_emri = IsEmri(1, durum="Teslim edildi", iscilik_ucreti=200)
    is_emri.kalem_ekle(1, 2, 450.5)
    assert is_emri.toplam_maliyet() == 1101.0


# --- IsEmriServisi: stok, kilit ve durum kurallari ---
from servisler import Servisler
from veritabani import VeriTabani
from hatalar import StokYetersizHatasi


@pytest.fixture
def kurulum():
    db = VeriTabani(":memory:")
    s = Servisler(db)
    musteri = s.musteri.ekle(ad_soyad="Ali Veli", telefon="", eposta="")
    cihaz = s.cihaz.ekle(musteri_id=musteri, tur="Laptop", marka="HP", model="X",
                         seri_no="")
    ram = s.parca.ekle(ad="RAM 8GB", birim_fiyat=450.5, stok=5)
    is_emri = s.is_emri.ekle(cihaz_id=cihaz, aciklama="Yavaş", durum="Bekliyor",
                             iscilik_ucreti=200)
    yield s, ram, is_emri
    db.kapat()


def test_parca_eklenince_stok_duser_cikarilinca_geri_gelir(kurulum):
    s, ram, e = kurulum
    s.is_emri.parca_ekle(e, ram, 2)
    assert s.parca.getir(ram).stok == 3
    assert s.is_emri.toplam_maliyet(e) == 1101.0
    s.is_emri.parca_adet_ayarla(e, ram, 1)
    assert s.parca.getir(ram).stok == 4
    s.is_emri.parca_cikar(e, ram)
    assert s.parca.getir(ram).stok == 5
    assert s.is_emri.parcalari_listele(e) == []


def test_stok_yetersizse_hicbir_sey_degismez(kurulum):
    s, ram, e = kurulum
    s.is_emri.parca_ekle(e, ram, 2)
    with pytest.raises(StokYetersizHatasi):
        s.is_emri.parca_ekle(e, ram, 4)
    with pytest.raises(StokYetersizHatasi):
        s.is_emri.parca_adet_ayarla(e, ram, 9)
    assert s.parca.getir(ram).stok == 3
    assert s.is_emri.parcalari_listele(e)[0]["adet"] == 2


def test_gecersiz_adet_stogu_degistirmez(kurulum):
    s, ram, e = kurulum
    for adet in (0, -1, 1.5, True):
        with pytest.raises(DogrulamaHatasi):
            s.is_emri.parca_ekle(e, ram, adet)
    assert s.parca.getir(ram).stok == 5


def test_teslim_edilince_parca_degistirilemez(kurulum):
    s, ram, e = kurulum
    s.is_emri.parca_ekle(e, ram, 2)
    for _ in range(3):
        s.is_emri.durum_ilerlet(e)
    with pytest.raises(GecersizDurumGecisiHatasi):
        s.is_emri.durum_ilerlet(e)
    for islem in (lambda: s.is_emri.parca_ekle(e, ram, 1),
                  lambda: s.is_emri.parca_adet_ayarla(e, ram, 1),
                  lambda: s.is_emri.parca_cikar(e, ram)):
        with pytest.raises(DogrulamaHatasi, match="değişiklik yapılamaz"):
            islem()
    assert s.parca.getir(ram).stok == 3


def test_guncellemede_durum_atlanamaz(kurulum):
    s, ram, e = kurulum
    alanlar = dict(cihaz_id=1, aciklama="Yavaş", iscilik_ucreti=200)
    with pytest.raises(GecersizDurumGecisiHatasi):
        s.is_emri.guncelle(e, durum="Teslim edildi", **alanlar)
    s.is_emri.guncelle(e, durum="İşlemde", **alanlar)
    with pytest.raises(GecersizDurumGecisiHatasi):
        s.is_emri.guncelle(e, durum="Bekliyor", **alanlar)


def test_is_emri_silinince_teslim_edilmediyse_stok_geri_gelir(kurulum):
    s, ram, e = kurulum
    s.is_emri.parca_ekle(e, ram, 2)
    s.is_emri.sil(e)
    assert s.parca.getir(ram).stok == 5


def test_cihazi_is_emri_olan_silinemez(kurulum):
    s, ram, e = kurulum
    with pytest.raises(DogrulamaHatasi, match="iş emri var"):
        s.cihaz.sil(1)