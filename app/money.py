from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CENT = Decimal("0.01")


def round_money(value: Decimal | float | str) -> Decimal:
    try:
        amount = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError("El importe debe ser numérico.") from error
    if not amount.is_finite():
        raise ValueError("El importe debe ser finito.")
    return amount.quantize(CENT, rounding=ROUND_HALF_UP)


def decimal_value(value: Decimal | float | str) -> Decimal:
    try:
        amount = Decimal(str(value))
    except InvalidOperation as error:
        raise ValueError("El importe debe ser numérico.") from error
    if not amount.is_finite():
        raise ValueError("El importe debe ser finito.")
    return amount


def to_database_money(value: Decimal | float | str) -> float:
    return float(round_money(value))


def from_database_money(value: Decimal | float | str) -> Decimal:
    return round_money(value)
