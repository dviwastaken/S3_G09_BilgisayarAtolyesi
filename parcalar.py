import sqlite3

from hatalar import DogrulamaHatasi, StokYetersizHatasi

PARCA_AD_MAX = 60


def _tam_sayi_mi(deger):
    # True/False da int sayiliyor, onlari ayri eliyoruz
    return type(deger) is int


def _sayi_mi(deger):
    return type(deger) in (int, float)


def _adet_kontrol(adet):
    # K11: adet 0'dan buyuk tam sayi olmali
    if not _tam_sayi_mi(adet) or adet <= 0:
        raise DogrulamaHatasi(f"Adet sıfırdan büyük bir tam sayı olmalı: {adet}")


class Parca:
    def __init__(self, ad, birim_fiyat, stok=0, id=None):
        # setter'lar calissin diye self._x degil self.x yazdim
        self.ad = ad
        self.birim_fiyat = birim_fiyat
        self.stok = stok
        self.id = id  # veritabanindan gelince dolu, yeni parcada None

    @property
    def ad(self):
        return self._ad

    @ad.setter
    def ad(self, deger):
        # K7: parca adi bos olamaz, en fazla 60 karakter
        if deger is None:
            deger = ""
        deger = deger.strip()
        if deger == "":
            raise DogrulamaHatasi("Parça adı boş olamaz.")
        if len(deger) > PARCA_AD_MAX:
            raise DogrulamaHatasi(f"Parça adı en fazla {PARCA_AD_MAX} karakter olabilir.")
        self._ad = deger

    @property
    def birim_fiyat(self):
        return self._birim_fiyat

    @birim_fiyat.setter
    def birim_fiyat(self, deger):
        # K8: birim fiyat sayi olmali ve negatif olamaz
        if not _sayi_mi(deger):
            raise DogrulamaHatasi(f"Birim fiyat sayı olmalı: {deger}")
        if deger < 0:
            raise DogrulamaHatasi(f"Birim fiyat negatif olamaz: {deger}")
        self._birim_fiyat = deger

    @property
    def stok(self):
        return self._stok

    @stok.setter
    def stok(self, deger):
        # K9: stok tam sayi olmali ve negatif olamaz
        if not _tam_sayi_mi(deger):
            raise DogrulamaHatasi(f"Stok tam sayı olmalı: {deger}")
        if deger < 0:
            raise DogrulamaHatasi(f"Stok negatif olamaz: {deger}")
        self._stok = deger

    def stok_dus(self, adet):
        # K10: stok yetmiyorsa hata, stok hic degismiyor
        _adet_kontrol(adet)
        if adet > self.stok:
            raise StokYetersizHatasi(
                f"“{self.ad}” için stok yetersiz: istenen {adet}, mevcut {self.stok}.")
        self.stok -= adet

    def stok_ekle(self, adet):
        _adet_kontrol(adet)
        self.stok += adet

    def alanlar(self):
        # VeriTabani.parca_ekle ve parca_guncelle bunlari istiyor
        return {"ad": self.ad, "birim_fiyat": self.birim_fiyat, "stok": self.stok}

    @classmethod
    def satirdan(cls, satir):
        return cls(satir["ad"], satir["birim_fiyat"], satir["stok"], id=satir["id"])

    def __str__(self):
        if self.id is None:
            return self.ad
        return f"#{self.id} {self.ad}"


class IsEmriKalemi:
    # kompozisyon: kalem bir Parca nesnesini icinde tutuyor
    def __init__(self, parca, adet):
        if not isinstance(parca, Parca):
            raise DogrulamaHatasi("Kalem için geçerli bir parça verilmeli.")
        self.parca = parca
        self.adet = adet

    @property
    def adet(self):
        return self._adet

    @adet.setter
    def adet(self, deger):
        _adet_kontrol(deger)
        self._adet = deger

    def satir_tutari(self):
        return self.parca.birim_fiyat * self.adet

    def __str__(self):
        return f"{self.parca.ad} x{self.adet}"


class ParcaServisi:
    def __init__(self, db):
        self.db = db

    def listele(self):
        return self.db.parca_listele()

    def nesneler(self):
        sonuc = []
        for satir in self.listele():
            sonuc.append(Parca.satirdan(satir))
        return sonuc

    def getir(self, id_):
        satir = self.db.parca_getir(id_)
        if satir is None:
            raise DogrulamaHatasi(f"Parça bulunamadı: #{id_}")
        return Parca.satirdan(satir)

    def ekle(self, **alanlar):
        # once Parca nesnesi olusturuyoruz, gecersizse burada hata firlatiyor
        parca = Parca(**alanlar)
        self._ad_kontrol(None, parca.ad)
        return self.db.parca_ekle(**parca.alanlar())

    def guncelle(self, id_, **alanlar):
        self.getir(id_)  # olmayan parcayi guncellemeye calismasin
        parca = Parca(**alanlar)
        self._ad_kontrol(id_, parca.ad)
        self.db.parca_guncelle(id_, **parca.alanlar())

    def _ad_kontrol(self, kendi_id, ad):
        yeni_ad = ad.strip().lower()
        for satir in self.db.parca_listele():
            if satir["id"] == kendi_id:
                continue
            if satir["ad"].strip().lower() == yeni_ad:
                raise DogrulamaHatasi(
                    f"Bu isimde bir parça zaten var (#{satir['id']}).")

    def sil(self, id_):
        try:
            self.db.parca_sil(id_)
        except sqlite3.IntegrityError as neden:
            # is_emri_parca.parca_id ON DELETE RESTRICT
            if "FOREIGN KEY" in str(neden):
                raise DogrulamaHatasi(
                    "Bu parça bir iş emrinde kullanıldığı için silinemez. "
                    "Önce iş emrinden çıkarın.") from neden
            raise

    # C'nin (IsEmriServisi) kullanacagi stok islemleri
    def stok_dus(self, parca_id, adet):
        with self.db.islem():
            parca = self.getir(parca_id)
            parca.stok_dus(adet)  # yetmezse burada hata, veritabani degismiyor
            self.db.parca_stok_degistir(parca_id, -adet)

    def stok_geri_ekle(self, parca_id, adet):
        with self.db.islem():
            parca = self.getir(parca_id)
            parca.stok_ekle(adet)
            self.db.parca_stok_degistir(parca_id, adet)
