from cihaz import cihaz_olustur
from hatalar import DogrulamaHatasi
from is_emri import IsEmri
from kisi import Musteri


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
        return self.db.musteri_ekle(**musteri.alanlar())

    def guncelle(self, id_, **alanlar):
        musteri = Musteri(**alanlar)
        self.db.musteri_guncelle(id_, **musteri.alanlar())

    def sil(self, id_):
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
        return self.db.cihaz_ekle(**cihaz.alanlar())

    def guncelle(self, id_, tur, **alanlar):
        cihaz = cihaz_olustur(tur, **alanlar)
        self.db.cihaz_guncelle(id_, **cihaz.alanlar())

    def sil(self, id_):
        self.db.cihaz_sil(id_)


class ParcaServisi(_Servis):
    def listele(self):
        return self.db.parca_listele()

    def ekle(self, **alanlar):
        return self.db.parca_ekle(**alanlar)

    def guncelle(self, id_, **alanlar):
        self.db.parca_guncelle(id_, **alanlar)

    def sil(self, id_):
        self.db.parca_sil(id_)


class IsEmriServisi(_Servis):
    def listele(self):
        return self.db.is_emri_listele()

    def ekle(self, **alanlar):
        self._tekrar_kontrol(alanlar)
        return self.db.is_emri_ekle(**alanlar)

    def _tekrar_kontrol(self, alanlar):
        # ayni cihaza, ayni aciklamayla, teslim edilmemis bir is emri varsa ikincisini eklemiyoruz
        yeni_aciklama = (alanlar.get("aciklama") or "").strip().lower()
        for satir in self.db.is_emri_listele():
            eski_aciklama = (satir["aciklama"] or "").strip().lower()
            if (satir["cihaz_id"] == alanlar.get("cihaz_id")
                    and eski_aciklama == yeni_aciklama
                    and satir["durum"] != "Teslim edildi"):
                raise DogrulamaHatasi(
                    f"Bu cihaz için aynı açıklamayla açık bir iş emri zaten var (#{satir['id']}).")

    def guncelle(self, id_, **alanlar):
        self.db.is_emri_guncelle(id_, **alanlar)

    def sil(self, id_):
        self.db.is_emri_sil(id_)

    def parcalari_listele(self, is_emri_id):
        return self.db.is_emri_parcalari(is_emri_id)

    def parca_ekle(self, is_emri_id, parca_id, adet):
        self.db.is_emrine_parca_ekle(is_emri_id, parca_id, adet)

    def parca_adet_ayarla(self, is_emri_id, parca_id, adet):
        self.db.is_emri_parca_adet_ayarla(is_emri_id, parca_id, adet)

    def parca_cikar(self, is_emri_id, parca_id):
        self.db.is_emrinden_parca_cikar(is_emri_id, parca_id)

    def toplam_maliyet(self, is_emri_id):
        # isci ucreti + (adet x birim fiyat) toplami, hesabi IsEmri sinifi yapiyor
        satir = self.db.is_emri_getir(is_emri_id)
        if satir is None:
            raise DogrulamaHatasi("İş emri bulunamadı.")
        is_emri = IsEmri(satir["cihaz_id"], satir["aciklama"], satir["durum"],
                         satir["iscilik_ucreti"])
        for parca in self.db.is_emri_parcalari(is_emri_id):
            is_emri.kalem_ekle(parca["parca_id"], parca["adet"],
                               parca["birim_fiyat"])
        return is_emri.toplam_maliyet()

    def durum_ilerlet(self, is_emri_id):
        raise NotImplementedError("Durum ilerletme henüz hazır değil.")


class Servisler:
    def __init__(self, db):
        self.musteri = MusteriServisi(db)
        self.cihaz = CihazServisi(db)
        self.parca = ParcaServisi(db)
        self.is_emri = IsEmriServisi(db)
