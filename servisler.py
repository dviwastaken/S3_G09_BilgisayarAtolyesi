from cihaz import cihaz_olustur
from hatalar import DogrulamaHatasi, GecersizDurumGecisiHatasi
from is_emri import IsEmri
from kisi import Musteri
from parcalar import ParcaServisi
from veritabani import DURUMLAR


def sadece_rakam(metin):
    sonuc = ""
    for harf in (metin or ""):
        if harf.isdigit():
            sonuc += harf
    return sonuc


class _Servis:
    def __init__(self, db):
        self.db = db


class MusteriServisi(_Servis):
    def listele(self):
        return self.db.musteri_listele()

    def nesneler(self):
        # satirlari Musteri nesnesine ceviriyor
        sonuc = []
        for satir in self.listele():
            sonuc.append(Musteri(**dict(satir)))
        return sonuc

    def ekle(self, **alanlar):
        # once Musteri nesnesi olusturuyoruz, gecersizse burada hata firlatiyor
        musteri = Musteri(**alanlar)
        self._musteri_cakisma_kontrol(None, musteri)
        return self.db.musteri_ekle(**musteri.alanlar())

    def guncelle(self, id_, **alanlar):
        musteri = Musteri(**alanlar)
        self._musteri_cakisma_kontrol(id_, musteri)
        self.db.musteri_guncelle(id_, **musteri.alanlar())

    def _musteri_cakisma_kontrol(self, kendi_id, musteri):
        # telefonda 0555... ile 555... ayni olsun diye son 10 haneye bakiyoruz
        yeni_telefon = sadece_rakam(musteri.telefon)[-10:]
        yeni_eposta = musteri.eposta.lower()
        for satir in self.db.musteri_listele():
            if satir["id"] == kendi_id:
                continue
            if yeni_telefon != "" and sadece_rakam(satir["telefon"])[-10:] == yeni_telefon:
                raise DogrulamaHatasi(
                    f"Bu telefon numarası başka bir müşteride kayıtlı (#{satir['id']}).")
            if yeni_eposta != "" and (satir["eposta"] or "").lower() == yeni_eposta:
                raise DogrulamaHatasi(
                    f"Bu e-posta başka bir müşteride kayıtlı (#{satir['id']}).")

    def sil(self, id_):
        for cihaz in self.db.cihaz_listele():
            if cihaz["musteri_id"] == id_:
                raise DogrulamaHatasi(
                    "Bu müşterinin kayıtlı cihazı var, silinemez. "
                    "Önce cihazlarını silin.")
        self.db.musteri_sil(id_)


class CihazServisi(_Servis):
    def listele(self):
        return self.db.cihaz_listele()

    def nesneler(self):
        # tur metnine gore Masaustu/Laptop/Diger nesnesi uretiyor
        sonuc = []
        for satir in self.listele():
            cihaz = cihaz_olustur(satir["tur"], musteri_id=satir["musteri_id"],
                                  marka=satir["marka"], model=satir["model"],
                                  seri_no=satir["seri_no"], id=satir["id"])
            sonuc.append(cihaz)
        return sonuc

    def ekle(self, tur, **alanlar):
        # burada da ayni sekilde once nesne olusturup dogruluyoruz
        cihaz = cihaz_olustur(tur, **alanlar)
        self._marka_model_kontrol(cihaz)
        self._seri_no_kontrol(None, cihaz)
        return self.db.cihaz_ekle(**cihaz.alanlar())

    def guncelle(self, id_, tur, **alanlar):
        cihaz = cihaz_olustur(tur, **alanlar)
        self._marka_model_kontrol(cihaz)
        self._seri_no_kontrol(id_, cihaz)
        self.db.cihaz_guncelle(id_, **cihaz.alanlar())

    def _marka_model_kontrol(self, cihaz):
        # ikisi birden bos olursa cihazi taniyamayiz
        if cihaz.marka == "" and cihaz.model == "":
            raise DogrulamaHatasi("Marka veya model girilmeli.")

    def _seri_no_kontrol(self, kendi_id, cihaz):
        if cihaz.seri_no == "":
            return
        for satir in self.db.cihaz_listele():
            if satir["id"] == kendi_id:
                continue
            if (satir["seri_no"] or "").lower() == cihaz.seri_no.lower():
                raise DogrulamaHatasi(
                    f"Bu seri numarası başka bir cihazda kayıtlı (#{satir['id']}).")

    def sil(self, id_):
        for is_emri in self.db.is_emri_listele():
            if is_emri["cihaz_id"] == id_:
                raise DogrulamaHatasi(
                    "Bu cihazın iş emri var, silinemez. Önce iş emirlerini silin.")
        self.db.cihaz_sil(id_)


class IsEmriServisi(_Servis):
    def __init__(self, db, parca_servisi):
        super().__init__(db)
        self.parca_servisi = parca_servisi

    def listele(self):
        return self.db.is_emri_listele()

    def ekle(self, **alanlar):
        # IsEmri nesnesi durum ve iscilik ucretini dogruluyor
        IsEmri(alanlar.get("cihaz_id"), alanlar.get("aciklama"),
               alanlar.get("durum"), alanlar.get("iscilik_ucreti"))
        self._tekrar_kontrol(None, alanlar)
        return self.db.is_emri_ekle(**alanlar)

    def _tekrar_kontrol(self, kendi_id, alanlar):
        # ayni cihaz + ayni aciklama + teslim edilmemis is emri varsa tekrar eklemiyoruz
        yeni_aciklama = (alanlar.get("aciklama") or "").strip().lower()
        for satir in self.db.is_emri_listele():
            if satir["id"] == kendi_id:
                continue
            eski_aciklama = (satir["aciklama"] or "").strip().lower()
            if (satir["cihaz_id"] == alanlar.get("cihaz_id")
                    and eski_aciklama == yeni_aciklama
                    and satir["durum"] != "Teslim edildi"):
                raise DogrulamaHatasi(
                    f"Bu cihaz için aynı açıklamayla açık bir iş emri zaten var (#{satir['id']}).")

    def guncelle(self, id_, **alanlar):
        eski = self._getir(id_)
        IsEmri(alanlar.get("cihaz_id"), alanlar.get("aciklama"),
               alanlar.get("durum"), alanlar.get("iscilik_ucreti"))
        self._durum_gecisi_kontrol(eski["durum"], alanlar.get("durum"))
        self._tekrar_kontrol(id_, alanlar)
        self.db.is_emri_guncelle(id_, **alanlar)

    def _durum_gecisi_kontrol(self, eski, yeni):
        # durum ayni kalabilir ya da tam bir adim ilerleyebilir (K13)
        if yeni == eski:
            return
        sira = DURUMLAR.index(eski)
        if sira + 1 >= len(DURUMLAR) or DURUMLAR[sira + 1] != yeni:
            raise GecersizDurumGecisiHatasi(
                f"Durum “{eski}” iken “{yeni}” yapılamaz, adım adım ilerletin.")

    def sil(self, id_):
        with self.db.islem():
            is_emri = self._getir(id_)
            # teslim edilmemis is emrinin parcalari kullanilmadi, stok geri donsun
            if is_emri["durum"] != "Teslim edildi":
                for parca in self.db.is_emri_parcalari(id_):
                    self.parca_servisi.stok_geri_ekle(parca["parca_id"], parca["adet"])
            self.db.is_emri_sil(id_)

    def _getir(self, is_emri_id):
        satir = self.db.is_emri_getir(is_emri_id)
        if satir is None:
            raise DogrulamaHatasi("İş emri bulunamadı.")
        return satir

    def _nesne(self, satir):
        return IsEmri(satir["cihaz_id"], satir["aciklama"], satir["durum"],
                      satir["iscilik_ucreti"])

    def _kalem_getir(self, is_emri_id, parca_id):
        kalem = self.db.is_emri_parca_getir(is_emri_id, parca_id)
        if kalem is None:
            raise DogrulamaHatasi("Bu parça iş emrinde yok.")
        return kalem

    def parcalari_listele(self, is_emri_id):
        return self.db.is_emri_parcalari(is_emri_id)

    def parca_ekle(self, is_emri_id, parca_id, adet):
        with self.db.islem():
            self._nesne(self._getir(is_emri_id)).kilit_kontrol()
            # stok yetmezse burada hata, hicbir sey degismiyor
            self.parca_servisi.stok_dus(parca_id, adet)
            self.db.is_emrine_parca_ekle(is_emri_id, parca_id, adet)

    def parca_adet_ayarla(self, is_emri_id, parca_id, adet):
        with self.db.islem():
            self._nesne(self._getir(is_emri_id)).kilit_kontrol()
            eski = self._kalem_getir(is_emri_id, parca_id)["adet"]
            if type(adet) is not int or adet <= 0:
                raise DogrulamaHatasi(
                    f"Adet sıfırdan büyük bir tam sayı olmalı: {adet}")
            fark = adet - eski
            if fark > 0:
                self.parca_servisi.stok_dus(parca_id, fark)
            elif fark < 0:
                self.parca_servisi.stok_geri_ekle(parca_id, -fark)
            self.db.is_emri_parca_adet_ayarla(is_emri_id, parca_id, adet)

    def parca_cikar(self, is_emri_id, parca_id):
        with self.db.islem():
            self._nesne(self._getir(is_emri_id)).kilit_kontrol()
            adet = self._kalem_getir(is_emri_id, parca_id)["adet"]
            self.parca_servisi.stok_geri_ekle(parca_id, adet)
            self.db.is_emrinden_parca_cikar(is_emri_id, parca_id)

    def toplam_maliyet(self, is_emri_id):
        # iscilik + parcalarin toplami, hesabi IsEmri sinifi yapiyor
        is_emri = self._nesne(self._getir(is_emri_id))
        for parca in self.db.is_emri_parcalari(is_emri_id):
            is_emri.kalem_ekle(parca["parca_id"], parca["adet"],
                               parca["birim_fiyat"])
        return is_emri.toplam_maliyet()

    def durum_ilerlet(self, is_emri_id):
        satir = self._getir(is_emri_id)
        is_emri = self._nesne(satir)
        is_emri.durum_ilerlet()  # gecersizse GecersizDurumGecisiHatasi
        self.db.is_emri_guncelle(is_emri_id, satir["cihaz_id"], satir["aciklama"],
                                 is_emri.durum, satir["iscilik_ucreti"])


class Servisler:
    def __init__(self, db):
        self.musteri = MusteriServisi(db)
        self.cihaz = CihazServisi(db)
        self.parca = ParcaServisi(db)
        self.is_emri = IsEmriServisi(db, self.parca)
