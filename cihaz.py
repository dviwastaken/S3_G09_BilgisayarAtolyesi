from abc import ABC, abstractmethod

from hatalar import DogrulamaHatasi

MAX_UZUNLUK = 100


def metin_temizle(alan_adi, deger):
    # None gelirse bos metin say, basindaki sonundaki bosluklari at
    if deger is None:
        deger = ""
    deger = deger.strip()
    if len(deger) > MAX_UZUNLUK:
        raise DogrulamaHatasi(f"{alan_adi} en fazla {MAX_UZUNLUK} karakter olabilir.")
    return deger


class Cihaz(ABC):
    # Masaustu, Laptop ve Diger'in atasi. Abstract oldugu icin Cihaz() yazilamaz.
    # Alt siniflar tur ve bakim_notu()'nu kendisi yazmak zorunda.

    def __init__(self, musteri_id, marka="", model="", seri_no="", id=None):
        self.musteri_id = musteri_id
        self.marka = marka
        self.model = model
        self.seri_no = seri_no
        self.id = id

    @property
    @abstractmethod
    def tur(self):
        pass

    @abstractmethod
    def bakim_notu(self):
        pass

    @property
    def musteri_id(self):
        return self._musteri_id

    @musteri_id.setter
    def musteri_id(self, deger):
        # K4: musteri_id 0'dan buyuk tam sayi olmali
        # (True da int sayiliyor o yuzden ayrica baktim)
        if type(deger) is not int or deger <= 0:
            raise DogrulamaHatasi("Cihaz için geçerli bir müşteri seçilmeli.")
        self._musteri_id = deger

    @property
    def marka(self):
        return self._marka

    @marka.setter
    def marka(self, deger):
        # K5: marka en fazla 100 karakter
        self._marka = metin_temizle("Marka", deger)

    @property
    def model(self):
        return self._model

    @model.setter
    def model(self, deger):
        # K5: model de ayni sekilde
        self._model = metin_temizle("Model", deger)

    @property
    def seri_no(self):
        return self._seri_no

    @seri_no.setter
    def seri_no(self, deger):
        # K6: seri no bos olabilir ama icinde bosluk olmamali
        deger = metin_temizle("Seri no", deger)
        if " " in deger or "\t" in deger:
            raise DogrulamaHatasi("Seri no boşluk içeremez.")
        self._seri_no = deger

    def alanlar(self):
        # VeriTabani.cihaz_ekle ve cihaz_guncelle bunlari istiyor
        return {"musteri_id": self.musteri_id,
                "tur": self.tur,
                "marka": self.marka,
                "model": self.model,
                "seri_no": self.seri_no}

    def __str__(self):
        isim = (self.marka + " " + self.model).strip()
        if isim == "":
            isim = "Cihaz"
        return f"{self.tur}: {isim}"


class Masaustu(Cihaz):
    tur = "Masaüstü"

    def bakim_notu(self):
        return "Kasa içini temizle, fan ve güç kaynağını kontrol et."


class Laptop(Cihaz):
    tur = "Laptop"

    def bakim_notu(self):
        return "Pil sağlığını, menteşeleri ve soğutma macununu kontrol et."


class Diger(Cihaz):
    tur = "Diğer"

    def bakim_notu(self):
        return "Genel görsel ve işlev kontrolü yap."


# veritabanindaki tur metninden sinifi bulmak icin
CIHAZ_SINIFLARI = {
    "Masaüstü": Masaustu,
    "Laptop": Laptop,
    "Diğer": Diger,
}


def cihaz_olustur(tur, **alanlar):
    # tur metnine bakip dogru alt sinifi olusturur
    if tur not in CIHAZ_SINIFLARI:
        raise DogrulamaHatasi(f"Geçersiz cihaz türü: {tur}")
    sinif = CIHAZ_SINIFLARI[tur]
    return sinif(**alanlar)
