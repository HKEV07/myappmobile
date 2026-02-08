from datetime import datetime
def parse_date(date_str):
    """Convertit une chaîne en objet date selon plusieurs formats."""
    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"❌ Format de date inconnu: {date_str}")

