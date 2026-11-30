class DogrulamaHatasi(ValueError):
    """Doğrulama hataları için temel sınıf."""
    pass


class StokYetersizHatasi(DogrulamaHatasi):
    """Stok yetersiz olduğunda fırlatılır."""
    pass


class GecersizDurumGecisiHatasi(DogrulamaHatasi):
    """Geçersiz durum geçişinde fırlatılır."""
    pass