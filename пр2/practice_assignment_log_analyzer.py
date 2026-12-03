"""Учебная версия после оптимизации.

Обе функции имеют ожидаемое O(N) время за счет set/dict.
logs — список словарей: request_id и ip — строки, status — целое число.
Другие поля игнорируются. threshold — положительное целое число.
Пустой список допустим. Входные данные менять нельзя.
Некорректные типы и отсутствие обязательных полей вне задания.
"""


def find_duplicate_requests(logs):
    """
    Принимает список логов в виде словарей:
    [{'request_id': 'req-123', 'ip': '192.168.1.1', 'endpoint': '/api/login', 'status': 200}, ...]
    Возвращает каждый повторяющийся request_id один раз,
    в порядке его второго появления. Входные логи не изменяются.
    """
    seen = set()
    added = set()
    duplicates = []

    for entry in logs:
        request_id = entry['request_id']
        if request_id in seen:
            if request_id not in added:
                added.add(request_id)
                duplicates.append(request_id)
        else:
            seen.add(request_id)

    return duplicates


def find_top_offenders(logs, threshold=3):
    """
    Находит IP-адреса, которые совершили запросы с кодом 401 или 403
    количество раз, превышающее или равное threshold.
    Каждый IP выдается один раз в порядке первого запроса этого IP
    со статусом 401/403, а не в порядке достижения порога.
    """
    counts = {}

    # Один проход: накапливаем счетчики, порядок вставки ключей
    # сохраняет первое появление IP среди ошибок.
    for entry in logs:
        if entry['status'] in (401, 403):
            ip = entry['ip']
            counts[ip] = counts.get(ip, 0) + 1

    return [ip for ip, count in counts.items() if count >= threshold]
