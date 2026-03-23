
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry
from collections import defaultdict

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    product = env['product.product'].search([('name', 'ilike', 'Clean Coal – Grade A (Coarse)')], limit=1)
    
    print(f"ANALYSIS OF ON-HAND QTY: 48 ({product.name})")
    print("-" * 60)
    
    quants = env['stock.quant'].search([
        ('product_id', '=', product.id),
        ('quantity', '>', 0),
        ('location_id.usage', '=', 'internal')
    ])
    
    by_loc = defaultdict(float)
    by_lot = defaultdict(float)
    
    print("WHERE IS IT?")
    for q in quants:
        loc_name = q.location_id.display_name
        lot_name = q.lot_id.name if q.lot_id else "No Lot"
        print(f"  {q.quantity} Tons | {loc_name} | {lot_name}")
        
        # Categorize
        if 'Quarantine' in loc_name or 'QC' in loc_name:
            by_loc['Waiting in QC (Quarantine)'] += q.quantity
        elif 'Finished Goods' in loc_name:
            by_loc['Available for Sale (Finished Goods)'] += q.quantity
        else:
            by_loc[loc_name] += q.quantity
            
    print("-" * 60)
    print("SUMMARY:")
    for cat, qty in by_loc.items():
        print(f"  {cat}: {qty} Tons")
        
    print(f"  TOTAL ON HAND: {sum(by_loc.values())} Tons")
