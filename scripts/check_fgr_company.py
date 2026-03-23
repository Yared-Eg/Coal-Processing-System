
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_fgr_company():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        fgr = env['coal.finished.receipt'].browse(1)
        if fgr.exists():
            print(f"FGR: {fgr.name} | Company: {fgr.company_id.name} (ID: {fgr.company_id.id})")
        
        users = env['res.users'].search([('login', '!=', 'portalsurvey')])
        for u in users:
            print(f"User: {u.name} | Company: {u.company_id.name}")

if __name__ == "__main__":
    check_fgr_company()
