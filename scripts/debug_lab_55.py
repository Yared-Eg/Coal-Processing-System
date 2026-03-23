
import sys
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(odoo_path)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

config_file = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
odoo.tools.config.parse_config(['-c', config_file])

db_name = 'Coal_pro'
registry = Registry(db_name)

def debug_lab_55(env):
    rec = env['coal.lab.analysis'].search([('name', '=', 'LAB/00055')], limit=1)
    if not rec:
        print("LAB/00055 not found")
        return

    print(f"Debug Analysis: {rec.name}")
    print(f"Lot: {rec.lot_id.name} (ID: {rec.lot_id.id})")
    print(f"Product: {rec.product_id.name} (Code: {rec.product_id.default_code})")
    print(f"Category: {rec.analysis_category}")
    print(f"Moisture Pass: {rec.is_moisture_pass}")
    print(f"GCV Pass: {rec.is_gcv_pass}")

    # 1. Source (Production)
    quarantine_loc = rec.lot_id.x_production_id.production_location_id or env.ref('stock.stock_location_locations_production', raise_if_not_found=False)
    print(f"Initial Quarantine Loc: {quarantine_loc}")
    
    if not quarantine_loc:
        quarantine_loc = env['stock.location'].search([('usage', '=', 'production')], limit=1)
        print(f"Fallback Quarantine Loc (Search): {quarantine_loc}")
    
    # 2. Destination
    stock_loc = False
    if rec.analysis_category == 'production':
        if rec.is_moisture_pass == 'PASS' and rec.is_gcv_pass == 'PASS':
            product_code = (rec.product_id.default_code or '').upper()
            target_name = 'Clean Coal – Grade A' if 'GRADE-A' in product_code else 'Clean Coal – Grade B'
            size_type = 'Fine' if 'FINE' in product_code else 'Coarse'
            
            full_loc_name = f"{target_name} ({size_type})"
            print(f"Target Loc Name: '{full_loc_name}'")
            
            stock_loc = env['stock.location'].search([('name', '=', full_loc_name), ('usage', '=', 'internal')], limit=1)
            print(f"Found Stock Loc (Exact): {stock_loc}")
            
            if not stock_loc:
                 stock_loc = env['stock.location'].search([('name', 'ilike', target_name), ('name', 'ilike', size_type)], limit=1)
                 print(f"Found Stock Loc (Fuzzy): {stock_loc}")
        else:
            print("Quality Check Failed (Not PASS/PASS)")
    
    if not stock_loc:
         stock_loc = env.ref('stock.stock_location_stock', raise_if_not_found=False)
         print(f"Fallback Stock Loc (Ref): {stock_loc}")

    if quarantine_loc and stock_loc:
        print("CONDITIONS MET: Ready to create Picking.")
        # Actually create it to fix the issue
        rec._action_auto_release_stock()
        env.cr.commit()
        print(f"Created Picking? {rec.sample_id.picking_id.name}")
    else:
        print("CONDITIONS FAILED: Missing Locs.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    debug_lab_55(env)
