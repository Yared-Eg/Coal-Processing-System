
import os
import sys

# Add Odoo paths
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def check_fgr_2():
    # Load config
    conf_path = r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
    odoo.tools.config.parse_config(['-c', conf_path])
    
    registry = Registry('Coal_pro')
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        fgr = env['coal.finished.receipt'].browse(2)
        if not fgr.exists():
            print("FAILURE: FGR ID 2 not found.")
            return

        print(f"FGR: {fgr.name} (ID: {fgr.id})")
        print(f"- MO: {fgr.production_id.name}")
        print(f"- State: {fgr.state}")
        print(f"- Lines: {len(fgr.line_ids)}")
        for line in fgr.line_ids:
            print(f"  - {line.product_id.name} | Lot: {line.lot_id.name if line.lot_id else 'None'}")

if __name__ == "__main__":
    check_fgr_2()
