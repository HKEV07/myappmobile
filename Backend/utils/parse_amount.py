import re
def parse_amount(value):
    try:
        if not value:
            return 0.0
        cleaned = re.sub(r'[^\d,.-]', '', str(value))
        cleaned = cleaned.replace(',', '.')
        return float(cleaned)
    except (ValueError, TypeError):
        return 0.0