from hatalar import DogrulamaHatasi, GecersizDurumGecisiHatasi
from veritabani import DURUMLAR

class IsEmri:
    def __init__(self, cihaz_id, aciklama= "", durum = DURUMLAR[0],
                 iscilik_ucreti= 0):
        if durum not in DURUMLAR:
            raise DogrulamaHatasi(f"Geçersiz durum: {durum}")
        # K12: iscilik ucreti negatif olamaz
        if iscilik_ucreti < 0:
            raise DogrulamaHatasi(f"İşçilik ücreti negatif olamaz: {iscilik_ucreti}")
        self.cihaz_id = cihaz_id
        self.aciklama = aciklama
        self.durum = durum
        self.iscilik_ucreti = iscilik_ucreti
        self.kalemler = []

    def kalem_ekle(self, parca_id, adet, birim_fiyat):
        # K11: adet 0'dan buyuk tam sayi olmali
        if type(adet) is not int or adet <= 0:
            raise DogrulamaHatasi(f"Adet sıfırdan büyük bir tam sayı olmalı: {adet}")
        # ayni parca varsa yeni kalem acmiyoruz, adedini artiriyoruz
        for kalem in self.kalemler:
            if kalem["parca_id"] == parca_id:
                kalem["adet"] += adet
                return
        self.kalemler.append({"parca_id": parca_id, "adet": adet, "birim_fiyat": birim_fiyat})

    def kalem_cikar(self, parca_id):
        for sira, kalem in enumerate(self.kalemler):
            if kalem["parca_id"] == parca_id:
                self.kalemler.pop(sira)
                return
        raise DogrulamaHatasi(f"Çıkarılmak istenen parça listede yok: {parca_id}")

    def toplam_maliyet(self):
        # K15: iscilik + her kalemin (adet x birim fiyat) toplami
        toplam = self.iscilik_ucreti
        for kalem in self.kalemler:
            toplam += kalem["adet"] * kalem["birim_fiyat"]
        return toplam

    def durum_ilerlet(self):
        # K13: durum sadece bir ileri gidebilir
        sonraki = {"Bekliyor": "İşlemde", "İşlemde": "Tamamlandı", "Tamamlandı": "Teslim edildi"}
        if self.durum not in sonraki:
            raise GecersizDurumGecisiHatasi(f"Bu durumdan ileri gidilemez: {self.durum}")
        self.durum = sonraki[self.durum]

    def kilit_kontrol(self):
        # K14: teslim edilen is emrinde parca degisikligi yapilamaz
        if self.durum == "Teslim edildi":
            raise DogrulamaHatasi(f"Teslim edilmiş iş emrinde değişiklik yapılamaz: {self.durum}")

