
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

def clean_phantom_fine(env):
    # 1. Find the phantom Fine Quant
    product_code = 'GRADE-B-FINE'
    products = env['product.product'].search([('default_code', '=', product_code)])
    if not products:
        print(f"Product {product_code} not found")
        return
        
    product = products[0]
    print(f"Checking product: {product.name}")
    
    # Search in any location with 'Quarantine' in name
    # Using domain to find location
    quants = env['stock.quant'].search([
        ('product_id', '=', product.id),
        ('location_id.name', 'ilike', 'Quarantine'),
        ('quantity', '>', 0)
    ])
    
    if quants:
        print(f"Found {len(quants)} phantom quants. Total Qty: {sum(quants.mapped('quantity'))}")
        for q in quants:
            print(f"Deleting Quant: {q.quantity} at {q.location_id.display_name}")
            # Delete directly
            env.cr.execute("DELETE FROM stock_quant WHERE id = %s", (q.id,))
            
        print("Phantom stock deleted.")
    else:
        print("No phantom Fine stock found in Quarantine.")
    
    # Verify remaining stock
    clean_quants = env['stock.quant'].search([
        ('product_id', '=', product.id),
        ('location_id.usage', '=', 'internal'),
        ('quantity', '>', 0)
    ])
    print("\nRemaining Valid Stock:")
    for q in clean_quants:
        print(f" - {q.quantity} at {q.location_id.display_name}")

    env.cr.commit()

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    clean_phantom_fine(env)
