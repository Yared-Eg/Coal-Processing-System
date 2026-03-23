
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Check a few specific examples to confirm for the user
    targets = ['WH/FGR/00053', 'WH/FGR/00062']
    pickings = env['stock.picking'].search([('name', 'in', targets)])
    
    print("Verification of Coarse and Grade B Flow:")
    for p in pickings:
        print(f"Picking: {p.name}")
        print(f"  Source: {p.location_id.display_name}")
        print(f"  Dest: {p.location_dest_id.display_name}")
        for move in p.move_ids:
            print(f"  Move: {move.product_id.name} | {move.location_id.name} -> {move.location_dest_id.name}")
