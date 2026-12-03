"""Тесты обоих модулей и бенчмарк без сторонних пакетов.

Тесты: python -m unittest -v practice_assignment_test_cart
Замер: python practice_assignment_test_cart.py --benchmark
Команды выполняются из папки с тремя Python-файлами.
"""
import argparse
from copy import deepcopy
from statistics import median
from time import perf_counter
import unittest

from practice_assignment_cart_module import calc_ord
from practice_assignment_log_analyzer import find_duplicate_requests, find_top_offenders


class TestCartModule(unittest.TestCase):
    def setUp(self):
        self.user = {'age': 25, 'reg_days': 100, 'is_blocked': False}
        self.items = [
            {'id': '1', 'name': 'Ноутбук', 'price': 50000.0, 'qty': 1, 'cat': 'tech'},
            {'id': '2', 'name': 'Мышь', 'price': 1000.0, 'qty': 2, 'cat': 'accessories'},
        ]

    def assert_result(self, result, subtotal, discount, tax, total):
        self.assertEqual(result, dict(subtotal=subtotal, discount=discount, tax=tax, total=total))

    def test_no_discount_and_keyword_api(self):
        self.assert_result(calc_ord(u=self.user, c=self.items, d_code='', vip=False),
                           52000.0, 0.0, 10400.0, 62400.0)

    def test_sale10(self):
        self.assert_result(calc_ord(self.user, self.items, 'SALE10'),
                           52000.0, 5200.0, 9360.0, 56160.0)

    def test_spring5(self):
        self.assert_result(calc_ord(self.user, self.items, 'SPRING5'),
                           52000.0, 2600.0, 9880.0, 59280.0)

    def test_unknown_code_and_case_are_ignored(self):
        for code in ('UNKNOWN', 'sale10', ' SALE10', 'SALE20'):
            with self.subTest(code=code):
                self.assert_result(calc_ord(self.user, self.items, code),
                                   52000.0, 0.0, 10400.0, 62400.0)

    def test_promo_category_blocks_both_codes(self):
        items = self.items + [{'price': 500.0, 'qty': 1, 'cat': 'promo'}]
        for code in ('SALE10', 'SPRING5'):
            with self.subTest(code=code):
                self.assert_result(calc_ord(self.user, items, code),
                                   52500.0, 0.0, 10500.0, 63000.0)

    def test_promo_category_keeps_vip_and_loyalty(self):
        self.user['reg_days'] = 366
        self.assert_result(calc_ord(self.user, [{'price': 1000.0, 'qty': 1, 'cat': 'promo'}], 'SALE10', True),
                           1000.0, 170.0, 166.0, 996.0)

    def test_all_discounts_add_from_original_subtotal(self):
        self.user['reg_days'] = 500
        self.assert_result(calc_ord(self.user, self.items, 'SALE10', True),
                           52000.0, 8940.0, 8612.0, 51672.0)

    def test_vip_only(self):
        self.assert_result(calc_ord(self.user, self.items, '', True),
                           52000.0, 3640.0, 9672.0, 58032.0)

    def test_loyalty_boundary(self):
        for days, discount in ((364, 0.0), (365, 0.0), (366, 100.0)):
            with self.subTest(days=days):
                self.user['reg_days'] = days
                self.assertEqual(calc_ord(self.user, self.items, '')['discount'], discount)

    def test_discount_is_capped(self):
        self.user['reg_days'] = 366
        self.assert_result(calc_ord(self.user, [{'price': 50.0, 'qty': 1}], 'SALE10', True),
                           50.0, 50.0, 0.0, 0.0)

    def test_age_boundary(self):
        for age in (17, 18, 19):
            with self.subTest(age=age):
                self.user['age'] = age
                result = calc_ord(self.user, self.items, '')
                if age < 18:
                    self.assertIsNone(result)
                else:
                    self.assert_result(result, 52000.0, 0.0, 10400.0, 62400.0)

    def test_none_and_blocked_user(self):
        self.assertIsNone(calc_ord(None, self.items, ''))
        self.user['is_blocked'] = True
        self.assertIsNone(calc_ord(self.user, self.items, ''))

    def test_optional_user_fields_keep_defaults(self):
        self.assertIsNone(calc_ord({}, self.items, ''))
        self.assert_result(calc_ord({'age': 18}, self.items, ''),
                           52000.0, 0.0, 10400.0, 62400.0)

    def test_empty_cart(self):
        self.assertIsNone(calc_ord(self.user, [], ''))

    def test_invalid_price_or_quantity(self):
        for price, qty in ((0, 1), (-100, 1), (100, 0), (100, -1)):
            with self.subTest(price=price, qty=qty):
                self.assertIsNone(calc_ord(self.user, self.items + [{'price': price, 'qty': qty}], ''))

    def test_round_only_output_fields(self):
        self.assert_result(calc_ord(self.user, [{'price': 0.04, 'qty': 1}], 'SALE10'),
                           0.04, 0.0, 0.01, 0.04)

    def test_inputs_are_not_modified(self):
        before = deepcopy((self.user, self.items))
        calc_ord(self.user, self.items, 'SALE10', True)
        self.assertEqual((self.user, self.items), before)


def log(request_id, ip='a', status=200):
    return {'request_id': request_id, 'ip': ip, 'status': status}


class TestLogAnalyzer(unittest.TestCase):
    def test_empty_logs(self):
        self.assertEqual(find_duplicate_requests([]), [])
        self.assertEqual(find_top_offenders([]), [])

    def test_unique_request_ids(self):
        self.assertEqual(find_duplicate_requests([log('a'), log('b')]), [])

    def test_duplicates_follow_second_occurrence(self):
        self.assertEqual(find_duplicate_requests([log(x) for x in ('b', 'a', 'a', 'b', 'a', 'c', 'c')]),
                         ['a', 'b', 'c'])

    def test_duplicate_id_independent_of_ip_and_status(self):
        self.assertEqual(find_duplicate_requests([log('x', 'a', 200), log('x', 'b', 403)]), ['x'])

    def test_threshold_inclusive_and_default(self):
        logs = [log(str(i), 'a', s) for i, s in enumerate((401, 403, 401, 200))]
        self.assertEqual(find_top_offenders(logs), ['a'])
        self.assertEqual(find_top_offenders(logs, 4), [])
        self.assertEqual(find_top_offenders(logs, 2), ['a'])

    def test_only_401_and_403_count(self):
        logs = [log(str(i), 'a', s) for i, s in enumerate((200, 400, 404, 500, 401, 403))]
        self.assertEqual(find_top_offenders(logs), [])
        self.assertEqual(find_top_offenders(logs, 2), ['a'])

    def test_offender_order_is_first_error_not_threshold_crossing(self):
        logs = [log(str(i), ip, s) for i, (ip, s) in enumerate((
            ('b', 200), ('a', 401), ('b', 403), ('b', 401), ('a', 403)))]
        self.assertEqual(find_top_offenders(logs, 2), ['a', 'b'])

    def test_each_ip_returned_once(self):
        self.assertEqual(find_top_offenders([log(str(i), 'a', 401) for i in range(5)], 1), ['a'])

    def test_repeated_request_ids_count_as_separate_entries(self):
        self.assertEqual(find_top_offenders([log('x', 'a', 401)] * 3), ['a'])

    def test_inputs_are_not_modified(self):
        logs = [log('x', 'a', 401), log('x', 'a', 403)]
        before = deepcopy(logs)
        find_duplicate_requests(logs)
        find_top_offenders(logs, 2)
        self.assertEqual(logs, before)


# Неизменяемые исходные алгоритмы только для сравнения времени.
def _baseline_duplicates(logs):
    seen, duplicates = [], []
    for entry in logs:
        request_id = entry['request_id']
        if request_id in seen:
            if request_id not in duplicates:
                duplicates.append(request_id)
        else:
            seen.append(request_id)
    return duplicates


def _baseline_offenders(logs, threshold=3):
    result = []
    for entry in logs:
        if entry['status'] in (401, 403):
            ip = entry['ip']
            count = sum(1 for x in logs if x['ip'] == ip and x['status'] in (401, 403))
            if count >= threshold and ip not in result:
                result.append(ip)
    return result


def run_benchmark(size=2000, repeats=3):
    """Генерация и проверка результатов выполняются вне измеряемого участка."""
    logs = [log('req-' + str(i % size), 'ip-' + str(i % 100), 401) for i in range(2 * size)]
    print('Записей:', len(logs), 'Повторов замера:', repeats)
    for name, baseline, current in (
        ('duplicates', _baseline_duplicates, find_duplicate_requests),
        ('offenders', _baseline_offenders, find_top_offenders),
    ):
        if current(logs) != baseline(logs):
            raise AssertionError(name + ': результат отличается от исходного алгоритма')
        times = []
        for function in (baseline, current):
            samples = []
            for _ in range(repeats):
                start = perf_counter()
                function(logs)
                samples.append(perf_counter() - start)
            times.append(median(samples))
        speedup = times[0] / times[1] if times[1] else float('inf')
        print(f'{name}: исходный={times[0]:.6f} с; текущий={times[1]:.6f} с; отношение={speedup:.2f}x')
    print('До оптимизации времена близки. Конкретное ускорение не гарантируется.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--benchmark', action='store_true')
    parser.add_argument('--size', type=int, default=2000)
    parser.add_argument('--repeats', type=int, default=3)
    args, unittest_args = parser.parse_known_args()
    if args.benchmark:
        if unittest_args:
            parser.error('неизвестные аргументы: ' + ' '.join(unittest_args))
        if args.size < 1 or args.repeats < 1:
            parser.error('--size и --repeats должны быть положительными')
        run_benchmark(args.size, args.repeats)
    else:
        unittest.main(argv=[__file__] + unittest_args)
