
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_all_approved_labs():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        labs = env['coal.lab.analysis'].search([('state', '=', 'approved')], order='id desc')
        print(f"FOUND {len(labs)} APPROVED LABS:")
        for lab in labs:
            mo = lab.sample_id.mo_id
            fgr = env['coal.finished.receipt'].search([('production_id', '=', mo.id)])
            print(f"- {lab.name} | MO: {mo.name if mo else 'N/A'} | FGR: {', '.join(fgr.mapped('name')) if fgr else 'MISSING'}")

if __name__ == "__main__":
    check_all_approved_labs()
