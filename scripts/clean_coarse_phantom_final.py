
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

def clean_coarse_phantom_final(env):
    product_code = 'GRADE-B-COARSE'
    products = env['product.product'].search([('default_code', '=', product_code)])
    if not products:
        print(f"Product {product_code} not found")
        return
        
    product = products[0]
    print(f"Checking product: {product.name} (ID: {product.id})")
    
    # Search in any location with 'Quarantine' in name
    quants = env['stock.quant'].search([
        ('product_id', '=', product.id),
        ('location_id.name', 'ilike', 'Quarantine'),
        ('quantity', '>', 0)
    ])
    
    if quants:
        print(f"Found {len(quants)} phantom quants. Total Qty: {sum(quants.mapped('quantity'))}")
        for q in quants:
            print(f"Deleting Quant: {q.quantity} at {q.location_id.display_name} (LocID: {q.location_id.id})")
            env.cr.execute("DELETE FROM stock_quant WHERE id = %s", (q.id,))
    else:
        print("No phantom Coarse stock found in Quarantine.")

    # Also check if any stock in Archived locations?
    quants_archived = env['stock.quant'].search([
        ('product_id', '=', product.id),
        ('location_id.active', '=', False),
        ('quantity', '>', 0)
    ])
    if quants_archived:
        print(f"Found {len(quants_archived)} quants in Archived locations.")
        for q in quants_archived:
             print(f"Deleting Quant: {q.quantity} at {q.location_id.display_name}")
             env.cr.execute("DELETE FROM stock_quant WHERE id = %s", (q.id,))

    # Verify remaining stock
    clean_quants = env['stock.quant'].search([
        ('product_id', '=', product.id),
        ('location_id.usage', '=', 'internal'),
        ('quantity', '>', 0)
    ])
    print("\nVerified Remaining Stock:")
    for q in clean_quants:
        print(f" - {q.quantity} at {q.location_id.display_name}")

    env.cr.commit()
    print("Cleanup Complete.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    clean_coarse_phantom_final(env)
