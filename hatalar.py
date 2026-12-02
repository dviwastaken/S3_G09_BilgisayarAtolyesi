class DogrulamaHatasi(ValueError):
    def __init__(self, mesaj="Girilen bilgi geçersiz."):
        super().__init__(mesaj)

class StokYetersizHatasi(DogrulamaHatasi):
    def __init__(self, mesaj="Stokta yeterli parça yok."):
        super().__init__(mesaj)

class GecersizDurumGecisiHatasi(DogrulamaHatasi):
    """Geçersiz durum geçişinde fırlatılır."""
    pass