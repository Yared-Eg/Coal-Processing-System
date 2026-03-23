
import logging
from odoo import api, SUPERUSER_ID

def check_locations(env):
    print("=" * 60)
    print("CHECKING LOCATIONS")
    print("=" * 60)
    
    # 1. Search by name match
    names = ['WH/Stock', 'Stock', 'Raw Coal (Under QC)', 'WH/Stock/Raw Coal (Under QC)', 'Raw Coal Stock']
    for name in names:
        locs = env['stock.location'].search(['|', ('name', '=', name), ('complete_name', '=', name)])
        for l in locs:
            print(f"MATCH: '{name}' -> id={l.id}, complete_name='{l.complete_name}', usage='{l.usage}'")

    # 2. Check XML IDs
    xmlids = ['stock.stock_location_stock', 'coal_operations_community.location_raw_qc']
    for xmlid in xmlids:
        try:
            res = env.ref(xmlid)
            print(f"XMLID: '{xmlid}' -> id={res.id}, complete_name='{res.complete_name}'")
        except Exception as e:
            print(f"XMLID: '{xmlid}' -> ERROR: {str(e)}")

if __name__ == '__main__':
    check_locations(env)
