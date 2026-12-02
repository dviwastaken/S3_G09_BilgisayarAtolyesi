class DogrulamaHatasi(ValueError):
    def __init__(self, mesaj="Girilen bilgi geçersiz."):
        super().__init__(mesaj)

class StokYetersizHatasi(DogrulamaHatasi):
    def __init__(self, mesaj="Stokta yeterli parça yok."):
        super().__init__(mesaj)

class GecersizDurumGecisiHatasi(DogrulamaHatasi):
    def __init__(self, mesaj="Bu durum geçişi yapılamaz."):
        super().__init__(mesaj)