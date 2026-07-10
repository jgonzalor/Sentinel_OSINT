import phonenumbers
from phonenumbers import carrier, geocoder, timezone

def analyze_phone(raw, default_region="MX"):
    num = phonenumbers.parse(raw, default_region)
    return {
      "Entrada": raw,
      "E.164": phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.E164),
      "Internacional": phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.INTERNATIONAL),
      "Nacional": phonenumbers.format_number(num, phonenumbers.PhoneNumberFormat.NATIONAL),
      "Posible": phonenumbers.is_possible_number(num),
      "Válido": phonenumbers.is_valid_number(num),
      "País / zona": geocoder.description_for_number(num, "es"),
      "Operador": carrier.name_for_number(num, "es"),
      "Zonas horarias": ", ".join(timezone.time_zones_for_number(num)),
      "Código país": num.country_code,
      "Número nacional": num.national_number,
    }
