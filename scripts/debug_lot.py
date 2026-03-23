import sys
import os
os.chdir(r"C:\Program Files\Odoo 19.0.20260201\server")
sys.path.insert(0, os.getcwd())
import odoo
import odoo.tools
import odoo.api
from odoo.modules.registry import Registry
odoo.tools.config.parse_config(['-c', 'odoo.conf'])
registry = Registry('Coal_pro')

with registry.cursor() as cr:
    env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    
    # Find the picking
    picking = env['stock.picking'].search([('name', '=', 'WH/IN/00072-20260317')], limit=1)
    if not picking:
        picking = env['stock.picking'].search([('name', 'like', 'WH/IN/00072')], limit=1)
    
    if picking:
        print(f"Picking: {picking.name} State: {picking.state}")
        for ml in picking.move_line_ids:
            print(f"  Lot: {ml.lot_id.name if ml.lot_id else 'None'} Product: {ml.product_id.default_code} Qty: {ml.quantity}")
            if ml.lot_id:
                lot = ml.lot_id
                print(f"  Lot QC: {lot.quality_state}")
                # Find lab analyses for this lot
                analyses = env['coal.lab.analysis'].search([('lot_id', '=', lot.id)])
                for a in analyses:
                    print(f"    Analysis: {a.name} State: {a.state} Category: {a.analysis_category} Result: {a.result} Agr: {a.agreement_result}")
                
                # Check quants
                quants = env['stock.quant'].search([('lot_id', '=', lot.id), ('quantity', '>', 0)])
                for q in quants:
                    print(f"    Quant: Location={q.location_id.complete_name} Qty={q.quantity}")
    else:
        print("Picking not found")
