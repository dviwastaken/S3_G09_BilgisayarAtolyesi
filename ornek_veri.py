import sys

from servisler import Servisler
from veritabani import VeriTabani

MUSTERILER = [
    ("Ahmet Yılmaz", "05321112233", "ahmet.yilmaz@mail.com"),
    ("Ayşe Demir", "05334445566", "ayse.demir@mail.com"),
    ("Mehmet Kaya", "05357778899", "mehmet.kaya@mail.com"),
    ("Fatma Çelik", "05421234567", "fatma.celik@mail.com"),
    ("Mustafa Şahin", "05439876543", "mustafa.sahin@mail.com"),
    ("Zeynep Arslan", "05051112200", "zeynep.arslan@mail.com"),
    ("Emre Doğan", "05062223311", "emre.dogan@mail.com"),
    ("Elif Öztürk", "05073334422", "elif.ozturk@mail.com"),
    ("Burak Aydın", "05384445533", "burak.aydin@mail.com"),
    ("İrem Koç", "05395556644", "irem.koc@mail.com"),
]

# (musteri sirasi, tur, marka, model, seri no)
CIHAZLAR = [
    (0, "Laptop", "Lenovo", "ThinkPad T14", "PF2A1B3C"),
    (1, "Masaüstü", "Dell", "OptiPlex 7090", "DL7090-001"),
    (2, "Laptop", "HP", "Pavilion 15", "5CD1234XYZ"),
    (3, "Diğer", "Canon", "PIXMA G3410", "CN3410-778"),
    (4, "Masaüstü", "Asus", "ROG Strix G15", "RS15-4421"),
    (5, "Laptop", "Apple", "MacBook Air M1", "C02ZK1ABMD6R"),
    (6, "Laptop", "Monster", "Abra A5", "MN-A5-0912"),
    (7, "Masaüstü", "MSI", "Pro DP21", "MSI-DP21-330"),
    (8, "Diğer", "TP-Link", "Archer C6", "TPL-C6-5521"),
    (9, "Laptop", "Acer", "Aspire 5", "NXA1BEY001"),
]

# (parca adi, birim fiyat, stok)
PARCALAR = [
    ("RAM 8GB DDR4", 450.0, 12),
    ("RAM 16GB DDR4", 800.0, 6),
    ("SSD 256GB", 650.0, 10),
    ("SSD 512GB", 1100.0, 8),
    ("Laptop Pili", 900.0, 3),
    ("Güç Kaynağı 500W", 750.0, 2),
    ("Termal Macun", 85.5, 25),
    ("Laptop Ekranı 15.6\"", 2300.0, 1),  # kalem sonrası 0 kalır
    ("Klavye (TR Q)", 350.0, 7),
    ("Soğutucu Fan", 180.0, 15),
]

# (cihaz sirasi, aciklama, durum, iscilik)
IS_EMIRLERI = [
    (0, "Açılmıyor, güç kaynağı kontrol edilecek", "Bekliyor", 200.0),
    (1, "Yavaş çalışıyor, SSD'ye geçilecek", "İşlemde", 250.0),
    (2, "Pil şarj olmuyor", "İşlemde", 150.0),
    (3, "Yazıcı kâğıt çekmiyor, bakım", "Bekliyor", 100.0),
    (4, "Aşırı ısınma, macun ve fan değişimi", "Tamamlandı", 300.0),
    (5, "Ekran çatlak", "Bekliyor", 400.0),
    (6, "Klavye tuşları çalışmıyor", "Tamamlandı", 120.0),
    (7, "RAM yükseltme", "Teslim edildi", 100.0),
    (8, "İnternet kopuyor, yazılım güncellemesi", "Teslim edildi", 80.0),
    (9, "Format ve program kurulumu", "Teslim edildi", 200.0),
]

# (is emri sirasi, parca sirasi, adet)
KALEMLER = [
    (1, 3, 1), (2, 4, 1), (4, 6, 1), (4, 9, 2), (5, 7, 1),
    (6, 8, 1), (7, 0, 2), (7, 6, 1), (9, 2, 1), (1, 6, 1),
]


def doldur(servisler):
    musteri_idleri = []
    for ad, telefon, eposta in MUSTERILER:
        id_ = servisler.musteri.ekle(ad_soyad=ad, telefon=telefon, eposta=eposta)
        musteri_idleri.append(id_)

    cihaz_idleri = []
    for m, tur, marka, model, seri in CIHAZLAR:
        id_ = servisler.cihaz.ekle(musteri_id=musteri_idleri[m], tur=tur,
                                   marka=marka, model=model, seri_no=seri)
        cihaz_idleri.append(id_)

    parca_idleri = []
    for ad, fiyat, stok in PARCALAR:
        id_ = servisler.parca.ekle(ad=ad, birim_fiyat=fiyat, stok=stok)
        parca_idleri.append(id_)

    is_emri_idleri = []
    for c, aciklama, durum, iscilik in IS_EMIRLERI:
        # parca eklenebilsin diye hepsi Bekliyor acilir, durum kalemlerden sonra verilir
        id_ = servisler.is_emri.ekle(cihaz_id=cihaz_idleri[c], aciklama=aciklama,
                                     durum="Bekliyor", iscilik_ucreti=iscilik)
        is_emri_idleri.append(id_)

    for e, p, adet in KALEMLER:
        servisler.is_emri.parca_ekle(is_emri_idleri[e], parca_idleri[p], adet)

    for id_, (c, aciklama, durum, iscilik) in zip(is_emri_idleri, IS_EMIRLERI):
        servisler.is_emri.db.is_emri_guncelle(id_, cihaz_idleri[c], aciklama, durum, iscilik)


def main():
    yol = sys.argv[1] if len(sys.argv) > 1 else "servis_takip.db"
    db = VeriTabani(yol)
    servisler = Servisler(db)
    if servisler.musteri.listele():
        print(f"{yol} boş değil, örnek veri eklenmedi.")
    else:
        doldur(servisler)
        print(f"{yol} içine 10'ar satır örnek veri eklendi.")
    db.kapat()


if __name__ == "__main__":
    main()
