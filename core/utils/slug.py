from django.utils.text import slugify


def turkish_to_ascii(text):
    """
    Türkçe karakterleri İngilizce karşılıklarına çevirir.
    """
    turkish_chars = {
        'ç': 'c', 'Ç': 'C',
        'ğ': 'g', 'Ğ': 'G',
        'ı': 'i', 'İ': 'I',
        'ö': 'o', 'Ö': 'O',
        'ş': 's', 'Ş': 'S',
        'ü': 'u', 'Ü': 'U',
    }
    for turkish, ascii_char in turkish_chars.items():
        text = text.replace(turkish, ascii_char)
    return text


def unique_slugify(instance, base_string, slug_field_name="slug"):
    """
    Verilen instance için base_string'ten slug üretir.
    
    - Türkçe karakterleri İngilizce'ye çevirir (slugify)
    - Küçük harf + '-' ile ayrılmış kelimeler üretir
    - Aynı slug varsa '-2', '-3' ekleyerek benzersiz hale getirir
    
    Args:
        instance: Model instance (örn. PartnerProfile)
        base_string: Slug'a çevrilecek string (örn. "korhan yatçılık test")
        slug_field_name: Slug alanının adı (varsayılan: "slug")
    
    Returns:
        str: Benzersiz slug (örn. "korhan-yatcilik-test")
    """
    # Önce Türkçe karakterleri ASCII'ye çevir, sonra slugify uygula
    ascii_text = turkish_to_ascii(base_string)
    slug_base = slugify(ascii_text)  # örn: "Korhan Yatçılık Test" -> "korhan-yatcilik-test"
    
    if not slug_base:
        slug_base = "partner"
    
    ModelClass = instance.__class__
    slug = slug_base
    counter = 2
    
    # Aynı slug başka kayıtla çakışıyor mu kontrol et
    while ModelClass.objects.filter(**{slug_field_name: slug}).exclude(pk=instance.pk).exists():
        slug = f"{slug_base}-{counter}"
        counter += 1
    
    setattr(instance, slug_field_name, slug)
    return slug

