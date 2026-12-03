"""Учебная версия после рефакторинга.

Публичный API: calc_ord(u, c, d_code, vip=False).
Имена параметров, значения по умолчанию и ключи результата сохраняются.

u: None либо словарь; age и reg_days — неотрицательные целые,
is_blocked — bool. Отсутствующие поля имеют значения 0, 0 и False.
c: список словарей с обязательными price (конечное число) и qty (целое).
cat — необязательная строка; id и name в расчете не используются.
d_code: строка; vip: bool. Прочие типы и поврежденные записи вне задания.

None возвращается для отсутствующего, заблокированного или
несовершеннолетнего пользователя, пустой корзины, price <= 0 или qty <= 0.
Правила скидок, налога и округления приведены в руководстве.
Функция только рассчитывает стоимость, заказ не сохраняет.
"""

MIN_AGE = 18
TAX_RATE = 0.20
DISCOUNT_SALE10 = 0.10
DISCOUNT_SPRING5 = 0.05
DISCOUNT_VIP = 0.07
LOYALTY_THRESHOLD_DAYS = 365
LOYALTY_BONUS = 100.0


def _is_valid_user(user):
    """Пользователь существует, не заблокирован и достиг совершеннолетия."""
    if user is None:
        return False
    if user.get('is_blocked', False):
        return False
    return user.get('age', 0) >= MIN_AGE


def _calculate_subtotal(cart_items):
    """Возвращает (subtotal, has_promo_item) либо None при недопустимой позиции."""
    subtotal = 0
    has_promo_item = False
    for item in cart_items:
        if item['price'] <= 0 or item['qty'] <= 0:
            return None
        subtotal += item['price'] * item['qty']
        if item.get('cat') == 'promo':
            has_promo_item = True
    return subtotal, has_promo_item


def _calculate_discount(subtotal, promo_code, has_promo_item, vip, reg_days):
    """Суммирует все скидки от исходной базы и ограничивает их величиной базы."""
    discount = 0

    # Промокод не действует при наличии хотя бы одного акционного товара.
    if not has_promo_item:
        if promo_code == 'SALE10':
            discount += subtotal * DISCOUNT_SALE10
        elif promo_code == 'SPRING5':
            discount += subtotal * DISCOUNT_SPRING5

    if vip:
        discount += subtotal * DISCOUNT_VIP

    if reg_days > LOYALTY_THRESHOLD_DAYS:
        discount += LOYALTY_BONUS

    return min(discount, subtotal)


def _build_result(subtotal, discount):
    """Считает налог и итог, округляя каждое из четырех выходных полей."""
    discounted_subtotal = subtotal - discount
    tax = discounted_subtotal * TAX_RATE
    total = discounted_subtotal + tax

    return {
        'subtotal': round(subtotal, 2),
        'discount': round(discount, 2),
        'tax': round(tax, 2),
        'total': round(total, 2),
    }


def calc_ord(u, c, d_code, vip=False):
    # Псевдонимы сохраняют публичные имена параметров, но делают код читаемым.
    user = u
    cart_items = c
    promo_code = d_code

    if not _is_valid_user(user):
        return None
    if not cart_items:
        return None

    base = _calculate_subtotal(cart_items)
    if base is None:
        return None
    subtotal, has_promo_item = base

    discount = _calculate_discount(
        subtotal,
        promo_code,
        has_promo_item,
        vip,
        user.get('reg_days', 0),
    )

    return _build_result(subtotal, discount)
