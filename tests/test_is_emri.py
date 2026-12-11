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