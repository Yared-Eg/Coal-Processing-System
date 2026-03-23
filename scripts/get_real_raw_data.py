
import sys
import os

# Set up Odoo environment
server_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(server_path)
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

# Configuration
odoo.tools.config.parse_config(['-c', os.path.join(server_path, 'odoo.conf')])
registry = Registry('Coal_pro')

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # 1. Find a Raw Coal Lot that has an approved lab analysis
    raw_lot = env['stock.lot'].search([
        ('product_id.default_code', 'in', ['RAW-COAL', 'ROM-COAL']),
        ('quality_state', '=', 'passed')
    ], limit=1)
    
    if raw_lot:
        print(f"RAW_LOT: Name={raw_lot.name}, Product={raw_lot.product_id.name}, Quality={raw_lot.quality_state}, Supplier={raw_lot.supplier_id.name}")
        
        # 2. Find the Lab Analysis
        lab = env['coal.lab.analysis'].search([('lot_id', '=', raw_lot.id), ('state', '=', 'approved')], limit=1)
        if lab:
            print(f"LAB_DATA: Name={lab.name}, GCV={lab.gcv_ar}, Ash={lab.ash_percent}, TM={lab.total_moisture_percent}, ApprovedBy={lab.write_uid.name}")
        else:
            print("NO_LAB_FOUND")
            
        # 3. Find the picking (Incoming GRN)
        picking = env['stock.picking'].search([('move_line_ids.lot_id', '=', raw_lot.id), ('picking_type_code', '=', 'incoming')], limit=1)
        if picking:
            print(f"PICKING_DATA: Name={picking.name}, Origin={picking.origin}, Weights: Gross={picking.first_weight}, Tare={picking.second_weight}")
        else:
            print("NO_PICKING_FOUND")
    else:
        print("NO_RAW_LOT_FOUND")
