
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def diagnose_lab_84():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        lab = env['coal.lab.analysis'].search([('name', '=', 'LAB/00084')], limit=1)
        if not lab:
            print("FAILURE: Lab record LAB/00084 not found.")
            return

        print(f"DIAGNOSIS FOR {lab.name}:")
        print(f"- State: {lab.state}")
        print(f"- Result (Int): {lab.result}")
        print(f"- Result (Agr): {lab.agreement_result}")
        print(f"- Sample: {lab.sample_id.name if lab.sample_id else 'MISSING'}")
        if lab.sample_id:
            print(f"  - Sample MO: {lab.sample_id.mo_id.name if lab.sample_id.mo_id else 'MISSING'}")
        print(f"- Lot: {lab.lot_id.name if lab.lot_id else 'MISSING'}")
        print(f"- Product: {lab.product_id.name if lab.product_id else 'MISSING'}")
        
        # Check if FGR type exists
        fgr_type = env.ref('coal_operations_community.picking_type_finished_goods_receipt', raise_if_not_found=False)
        print(f"- FGR Type XML ID: {'FOUND' if fgr_type else 'MISSING'}")
        
        if not fgr_type:
            fgr_type_search = env['stock.picking.type'].search([('sequence_code', '=', 'FGR')], limit=1)
            print(f"- FGR Type Search (code=FGR): {'FOUND' if fgr_type_search else 'MISSING'}")

if __name__ == "__main__":
    diagnose_lab_84()
