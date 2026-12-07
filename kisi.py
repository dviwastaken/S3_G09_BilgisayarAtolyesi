import re
from abc import ABC, abstractmethod

from hatalar import DogrulamaHatasi

# telefon 10 ile 12 rakam arasinda olmali (basinda +90 olabilir diye 12)
TELEFON_DESENI = re.compile(r"\d{10,12}")
EPOSTA_DESENI = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class Kisi(ABC):
    # Musteri'nin atasi. Direkt Kisi() yazilamaz, abstract cunku

    def __init__(self, ad_soyad, telefon="", eposta=""):
        # setter'lar calissin diye self._x degil self.x yazdim
        self.ad_soyad = ad_soyad
        self.telefon = telefon
        self.eposta = eposta

    @property
    def ad_soyad(self):
        return self._ad_soyad

    @ad_soyad.setter
    def ad_soyad(self, deger):
        # K1: ad soyad bos olamaz
        if deger is None:
            deger = ""
        deger = deger.strip()
        if deger == "":
            raise DogrulamaHatasi("Ad soyad boş olamaz.")
        self._ad_soyad = deger

    @property
    def telefon(self):
        return self._telefon

    @telefon.setter
    def telefon(self, deger):
        # K2: bos birakilabilir, doluysa 10-12 rakam olmali
        if deger is None:
            deger = ""
        deger = deger.strip()
        if deger != "":
            # bosluk, tire, parantez ve + isaretlerini at, geriye rakam kalsin
            sadece_rakam = re.sub(r"[\s\-()+]", "", deger)
            if not TELEFON_DESENI.fullmatch(sadece_rakam):
                raise DogrulamaHatasi("Telefon 10-12 rakamdan oluşmalı.")
        self._telefon = deger

    @property
    def eposta(self):
        return self._eposta

    @eposta.setter
    def eposta(self, deger):
        # K3: bos birakilabilir, doluysa ornek@alan.com gibi olmali
        if deger is None:
            deger = ""
        deger = deger.strip()
        if deger != "" and not EPOSTA_DESENI.fullmatch(deger):
            raise DogrulamaHatasi("E-posta biçimi geçersiz.")
        self._eposta = deger

    @abstractmethod
    def __str__(self):
        pass


class Musteri(Kisi):
    def __init__(self, ad_soyad, telefon="", eposta="", id=None):
        super().__init__(ad_soyad, telefon, eposta)
        self.id = id  # veritabanindan gelince dolu, yeni musteride None

    def alanlar(self):
        # VeriTabani.musteri_ekle ve musteri_guncelle bunlari istiyor
        return {"ad_soyad": self.ad_soyad,
                "telefon": self.telefon,
                "eposta": self.eposta}

    def __str__(self):
        if self.id is None:
            return self.ad_soyad
        return f"#{self.id} {self.ad_soyad}"
