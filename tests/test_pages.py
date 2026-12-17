"""Exercise the built browser API against the original Python service."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from scripts.build_pages import build_site
from scripts.resilio_api import PROJECT_ROOT, ResilioService


NODE = shutil.which('node')


def assert_parity(actual, expected):
    if isinstance(expected, dict):
        assert actual.keys() == expected.keys()
        for name, value in expected.items():
            assert_parity(actual[name], value)
    elif isinstance(expected, list):
        assert len(actual) == len(expected)
        for got, want in zip(actual, expected):
            assert_parity(got, want)
    elif isinstance(expected, float):
        assert actual == pytest.approx(expected, rel=1e-11, abs=1e-9)
    else:
        assert actual == expected


@pytest.mark.skipif(NODE is None, reason='Install Node.js to check Pages API parity')
def test_pages_api_matches_python(tmp_path):
    site = tmp_path / 'site'
    build_site(site)
    assert not list(site.rglob('*.csv'))
    backend = ResilioService(PROJECT_ROOT / 'Data/demo/resilio_demo.csv')
    items = backend.items()
    cases = [
        ('health', [], backend.health()),
        ('items', [], {'items': items}),
        ('overview', [], backend.overview()),
        ('presets', [], backend.presets()),
    ]
    for item in items:
        sku, warehouse = item['sku_id'], item['warehouse_id']
        cases.extend([
            ('suggestedStock', [sku, warehouse], backend.suggested_stock(sku, warehouse)),
            ('forecast', [sku, warehouse, 14], backend.forecast(sku, warehouse)),
        ])
    # Cover both backorder modes, no disruption, and near the max projection horizon.
    for item in (items[0], items[len(items)//2], items[-1]):
        sku, warehouse = item['sku_id'], item['warehouse_id']
        cases.extend([
            ('history', [sku, warehouse], backend.history(sku, warehouse)),
            ('presets', [sku, warehouse], backend.presets(sku, warehouse)),
            ('forecast', [sku, warehouse, 1], backend.forecast(sku, warehouse, 1)),
        ])
        for backorders in (False, True):
            for delay, loss, expedite in ((0, 0, 0), (5, 0.35, 3), (60 - item['lead_time_days'], 1, 20)):
                inputs = {
                    'sku_id': sku, 'warehouse_id': warehouse,
                    'opening_stock': 15, 'order_units': 100, 'demand_multiplier': 1.5,
                    'delay_days': delay, 'shipment_loss_fraction': loss,
                    'extra_stock_units': 25, 'expedite_days': expedite, 'allow_backorders': backorders,
                }
                cases.append(('simulate', [inputs], backend.simulate(inputs)))
    comparison = subprocess.run(
        [NODE, Path(__file__).with_name('pages_api_runner.cjs'), site],
        input=json.dumps([[method, args] for method, args, _ in cases]),
        capture_output=True, text=True, check=True, timeout=30,
    )
    results = json.loads(comparison.stdout)
    assert len(results) == len(cases)
    for result, (method, args, expected) in zip(results, cases):
        try:
            assert_parity(result, expected)
        except AssertionError as error:
            raise AssertionError(f'Pages {method}({args}) differs from Python') from error
