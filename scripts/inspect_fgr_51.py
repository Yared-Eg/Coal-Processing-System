
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    picking = env['stock.picking'].search([('name', '=', 'WH/FGR/00051')], limit=1)
    if not picking:
        print("Picking WH/FGR/00051 not found.")
    else:
        print(f"Picking: {picking.name}")
        print(f"Origin: {picking.origin}")
        print(f"Production: {picking.production_id.name if picking.production_id else 'None'}")
        for move in picking.move_ids:
            print(f"  Move: {move.product_id.display_name} - Qty: {move.product_uom_qty}")
        
    # Check linked Lab Analysis if possible via origin
    if picking and picking.origin:
        import re
        match = re.search(r'LAB/\d+', picking.origin)
        if match:
            lab_code = match.group(0)
            lab = env['coal.lab.analysis'].search([('name', '=', lab_code)], limit=1)
            if lab:
                print(f"Linked Lab: {lab.name}")
                print(f"Lab Product: {lab.product_id.display_name}")
