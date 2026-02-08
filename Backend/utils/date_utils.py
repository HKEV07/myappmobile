from datetime import datetime, date
from typing import List, Dict, Tuple

def convertir_date_fr_en(date_str: str) -> str:
    """
    Convertit une date au format 'JJ/MM/AAAA' en 'AAAA-MM-JJ'.

    Args:
        date_str (str): Date en format français.
    Returns:
        str: Date au format ISO (AAAA-MM-JJ).
    Raises:
        ValueError: Si le format de date est invalide.
    """
    try:
        parsed_date = datetime.strptime(date_str, "%d/%m/%Y").date()
        return parsed_date.strftime("%Y-%m-%d")
    except ValueError as e:
        raise ValueError(f"Format de date invalide : {date_str}") from e


def trouver_dates_extremes(transactions: List[Dict]) -> Tuple[date, date]:
    """
    Trouve la date la plus ancienne (date_init) et la plus récente (date_end)
    parmi toutes les transactions.

    Args:
        transactions (List[Dict]): Liste de transactions avec 'date_operation' (str ou date).

    Returns:
        Tuple[date, date]: (date_init, date_end)

    Raises:
        ValueError: Si la liste est vide ou si une date est invalide.
    """
    if not transactions:
        raise ValueError("Aucune transaction fournie")

    parsed_dates: List[date] = []
    for transaction in transactions:
        raw_date = transaction.get("date_operation")
        if isinstance(raw_date, str):
            try:
                parsed_date = datetime.strptime(raw_date, "%d/%m/%Y").date()
            except ValueError as e:
                raise ValueError(f"Date de transaction invalide : {raw_date}") from e
        elif isinstance(raw_date, date):
            parsed_date = raw_date
        else:
            raise TypeError(f"Type de date non pris en charge : {type(raw_date)}")

        parsed_dates.append(parsed_date)

    date_init = min(parsed_dates)
    date_end = max(parsed_dates)
    return date_init, date_end
