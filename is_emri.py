from hatalar import DogrulamaHatasi
from veritabani import DURUMLAR

class IsEmri:
    def __init__(self, cihaz_id, aciklama= "", durum = DURUMLAR[0],
                 iscilik_ucreti= 0):
        if durum not in DURUMLAR:
            raise DogrulamaHatasi(f"Geçersiz durum: {durum}")
        if iscilik_ucreti < 0:
            raise DogrulamaHatasi(f"İşçilik ücreti negatif olamaz: {iscilik_ucreti}")
        self.cihaz_id = cihaz_id
        self.aciklama = aciklama
        self.durum = durum
        self.iscilik_ucreti = iscilik_ucreti
        self.kalemler = []