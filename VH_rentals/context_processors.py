from django.conf import settings


def branding(request):
    digits = settings.VH_CONTACT_PHONE
    whatsapp = digits if digits.startswith('91') and len(digits) == 12 else '91' + digits
    return {'vh_contact_phone': digits, 'vh_whatsapp_phone': whatsapp}
