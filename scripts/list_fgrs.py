
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def list_fgrs():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        fgrs = env['coal.finished.receipt'].search([], order='id desc', limit=10)
        print("LAST 10 FINISHED GOODS RECEIPTS:")
        for fgr in fgrs:
            print(f"ID: {fgr.id} | Name: {fgr.name} | MO: {fgr.production_id.name} | State: {fgr.state} | Date: {fgr.date_receipt}")

if __name__ == "__main__":
    list_fgrs()
