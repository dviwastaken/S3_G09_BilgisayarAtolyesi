class DogrulamaHatasi(ValueError):
    def __init__(self, mesaj="Girilen bilgi geçersiz."):
        super().__init__(mesaj)

class StokYetersizHatasi(DogrulamaHatasi):
    """Stok yetersiz olduğunda fırlatılır."""
    pass


class GecersizDurumGecisiHatasi(DogrulamaHatasi):
    """Geçersiz durum geçişinde fırlatılır."""
    pass