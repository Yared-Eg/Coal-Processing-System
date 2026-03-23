
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def diagnose_fgr():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        fgr = env['coal.finished.receipt'].search([('name', '=', 'FGR/26/0001')], limit=1)
        if not fgr:
            print("FAILURE: FGR FGR/26/0001 not found.")
            return

        print(f"DIAGNOSIS FOR {fgr.name}:")
        print(f"- MO: {fgr.production_id.name}")
        print(f"- State: {fgr.state}")
        print(f"- Lines:")
        for line in fgr.line_ids:
            try:
                print(f"  - Product: {line.product_id.name}")
                print(f"  - Lot: {line.lot_id.name if line.lot_id else 'MISSING'}")
                print(f"  - Net Weight: {line.net_weight}")
            except:
                print("  - [Encoding Error skipping line]")

if __name__ == "__main__":
    diagnose_fgr()
