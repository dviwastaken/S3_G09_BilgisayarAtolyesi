import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from hatalar import DogrulamaHatasi  # noqa: E402
from is_emri import IsEmri  # noqa: E402


# IsEmri testleri (K12-K15)

def test_k12_iscilik_ucreti_gecerli():
    assert IsEmri(1, iscilik_ucreti=0).iscilik_ucreti == 0
    assert IsEmri(1, iscilik_ucreti=250.5).iscilik_ucreti == 250.5


def test_k12_iscilik_ucreti_negatif():
    with pytest.raises(DogrulamaHatasi):
        IsEmri(1, iscilik_ucreti=-1)