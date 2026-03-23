
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID

def diagnose_lab_85():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    # In Odoo 17/18/19, registry is usually accessed via odoo.registry
    # or odoo.modules.registry.Registry
    try:
        from odoo.modules.registry import Registry
        registry = Registry('Coal_pro')
    except Exception as e:
        print(f"Failed to get registry: {e}")
        return

    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        lab = env['coal.lab.analysis'].search([('name', '=', 'LAB/00085')], limit=1)
        if not lab:
            print("FAILURE: Lab record LAB/00085 not found.")
            return

        print(f"DIAGNOSIS FOR {lab.name}:")
        print(f"- State: {lab.state}")
        print(f"- Result (Int): {lab.result}")
        print(f"- Result (Agr): {lab.agreement_result}")
        print(f"- Is Override: {lab.is_override}")
        print(f"- Sample: {lab.sample_id.name if lab.sample_id else 'MISSING'}")
        
        if lab.sample_id:
            print(f"  - Sample MO: {lab.sample_id.mo_id.name if lab.sample_id.mo_id else 'MISSING'}")
            print(f"  - Sample MO ID: {lab.sample_id.mo_id.id if lab.sample_id.mo_id else 'None'}")
            print(f"  - Sample State: {lab.sample_id.state}")
        
        print(f"- Lot: {lab.lot_id.name if lab.lot_id else 'MISSING'}")
        print(f"- Product: {lab.product_id.name if lab.product_id else 'MISSING'}")
        
        # Check for FGR
        if lab.sample_id and lab.sample_id.mo_id:
            fgr = env['coal.finished.receipt'].search([('production_id', '=', lab.sample_id.mo_id.id)])
            print(f"- Found {len(fgr)} FGRs for this MO: {', '.join(fgr.mapped('name'))}")
        
        # Check for error logs in chatter
        messages = env['mail.message'].search([('model', '=', 'coal.lab.analysis'), ('res_id', '=', lab.id)], order='id desc')
        print("- Recent Chatter Messages:")
        for m in messages[:5]:
            print(f"  [{m.date}] {m.author_id.name}: {m.body[:100]}...")

if __name__ == "__main__":
    diagnose_lab_85()
