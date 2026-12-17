"""Build a static Resilio site from the checked-in synthetic demo dataset."""

import argparse
import json
import shutil
from pathlib import Path

from scripts.resilio_api import FRONTEND_ROOT, PROJECT_ROOT, ResilioService


def write_json(path, value):
    path.write_text(json.dumps(value, allow_nan=False, separators=(',', ':')), encoding='utf-8')


def build_site(output):
    service = ResilioService(PROJECT_ROOT / 'Data/demo/resilio_demo.csv')
    ridge, encoder, scaler, _ = service.model_context
    shutil.copytree(FRONTEND_ROOT, output, ignore=shutil.ignore_patterns('pages-api.js'))
    shutil.copyfile(FRONTEND_ROOT / 'js/pages-api.js', output / 'js/api.js')
    data = output / 'data'
    data.mkdir()
    (data / 'pairs').mkdir()
    items = service.items()
    health = service.health()
    write_json(data / 'catalog.json', {
        'health': health,
        'items': items,
        'overview': service.overview(),
        'presets': service.presets(),
    })
    write_json(data / 'model.json', {
        'intercept': float(ridge.intercept_),
        'coef': ridge.coef_.tolist(),
        'mean': scaler.mean_.tolist(),
        'scale': scaler.scale_.tolist(),
        'skus': encoder.categories_[0].tolist(),
        'warehouses': encoder.categories_[1].tolist(),
    })
    seen = set()
    for index, item in enumerate(items):
        sku, warehouse = item['sku_id'], item['warehouse_id']
        if (sku, warehouse) in seen or item['lead_time_days'] < 1:
            raise ValueError(f'{sku} at {warehouse} must have one positive lead time')
        seen.add((sku, warehouse))
        history = service.history(sku, warehouse)
        if len(history['history']) < 14 or history['history'][-1]['date'] != health['data_through']:
            raise ValueError(f'{sku} at {warehouse} must have 14 days of history and include the latest date')
        write_json(data / 'pairs' / f'{index}.json', {
            'history': history,
            'suggested_stock': service.suggested_stock(sku, warehouse),
        })


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('_site'), help='New directory for the site')
    build_site(parser.parse_args().output)
