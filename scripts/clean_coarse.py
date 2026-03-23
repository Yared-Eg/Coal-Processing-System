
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

def clean_phantom_coarse(env):
    # 1. Find the phantom Coarse Quant
    # Product: GRADE-B-COARSE
    # Location: Quarantine - Clean Coarse Coal
    
    products = env['product.product'].search([('default_code', '=', 'GRADE-B-COARSE')])
    if not products:
        print("Product GRADE-B-COARSE not found")
        return
        
    product = products[0]
    print(f"Checking product: {product.name}")
    
    quants = env['stock.quant'].search([
        ('product_id', '=', product.id),
        ('location_id.name', 'ilike', 'Quarantine'),
        ('quantity', '>', 0)
    ])
    
    if quants:
        print(f"Found {len(quants)} phantom quants. Total Qty: {sum(quants.mapped('quantity'))}")
        for q in quants:
            print(f"Deleting Quant: {q.quantity} at {q.location_id.display_name}")
            # Direct SQL delete to bypass constraints like 'done' moves checking
            env.cr.execute("DELETE FROM stock_quant WHERE id = %s", (q.id,))
    else:
        print("No phantom Coarse stock found in Quarantine.")

    # 2. Verify/Fix Location Hierarchy
    # Ensure 'Quarantine' locations are NOT under 'WH'
    # Find locations with 'Quarantine' in name that are children of WH (Input/Stock/etc)
    
    wh = env['stock.warehouse'].search([], limit=1)
    if wh:
        view_loc = wh.view_location_id
        print(f"Checking Warehouse Root: {view_loc.name}")
        
        quarantine_locs = env['stock.location'].search([
            ('name', 'ilike', 'Quarantine'),
            ('location_id', 'child_of', view_loc.id)
        ])
        
        if quarantine_locs:
            print(f"Found {len(quarantine_locs)} Quarantine locations inside WH. Moving them to Root...")
            for loc in quarantine_locs:
                if loc.location_id: # Only if it has a parent
                    print(f"Moving {loc.display_name} to Root")
                    loc.write({'location_id': False}) # Make it a root location

    env.cr.commit()
    print("Cleanup Complete.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    clean_phantom_coarse(env)
