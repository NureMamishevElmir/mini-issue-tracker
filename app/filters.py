def matches_status(issue, value):
    if value is None:
        return True
    return issue["status"] == value

def matches_priority(issue, value):
    """Повертає True, якщо issue проходить фільтр за пріоритетом.

    - value is None -> фільтр вимкнено, повертає True.
    - Інакше True лише при точному збігу issue["priority"] з value
      (регістр важливий).

    Функція чиста: не змінює issue і не звертається до бази.
    """
    if value is None:
        return True
    return issue["priority"] == value