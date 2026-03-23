
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00171')], limit=1)
    if mo:
        print(f"MO: {mo.name}")
        print(f"Product: {mo.product_id.name}")
        print(f"Qty Produced: {mo.qty_produced}")
        print(f"State: {mo.state}")
        
        # Check specific samples/labs for this MO
        labs = env['coal.lab.analysis'].search([
            ('sample_id.mo_id', '=', mo.id),
            ('product_id', 'ilike', 'Coarse')
        ])
        
        print("\nAssociated Coarse Labs:")
        for lab in labs:
            fgr_status = lab.fgr_id.state if lab.fgr_id else "NO PICKING"
            print(f"  - {lab.name} | Result: {lab.agreement_result} | FGR: {lab.fgr_id.name if lab.fgr_id else 'None'} ({fgr_status})")
