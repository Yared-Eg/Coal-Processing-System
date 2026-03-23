
import sys
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
if odoo_path not in sys.path:
    sys.path.append(odoo_path)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

config_file = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
db_name = 'Coal_pro'

def archive_types():
    odoo.tools.config.parse_config(['-c', config_file])
    registry = Registry(db_name)
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        
        # 1. Archive "Finished Goods Receipt"
        # Try finding by XML ID first
        try:
            pt_fgr = env.ref('coal_operations_community.picking_type_finished_goods_receipt', raise_if_not_found=False)
            if pt_fgr:
                print(f"Archiving {pt_fgr.name}...")
                pt_fgr.active = False
            else:
                # Fallback to name search
                res = env['stock.picking.type'].search([('name', '=', 'Finished Goods Receipt')])
                for r in res:
                    print(f"Archiving {r.name} (by name search)...")
                    r.active = False
        except Exception as e:
            print(f"Error archiving FGR: {e}")

        # 2. Archive "Move to Quarantine"
        try:
            pt_q = env.ref('coal_operations_community.picking_type_quarantine', raise_if_not_found=False)
            if pt_q:
                print(f"Archiving {pt_q.name}...")
                pt_q.active = False
            else:
                 # Fallback to name search
                res = env['stock.picking.type'].search([('name', '=', 'Move to Quarantine')])
                for r in res:
                    print(f"Archiving {r.name} (by name search)...")
                    r.active = False
        except Exception as e:
            print(f"Error archiving Quarantine: {e}")
            
        env.cr.commit()
        print("Done.")

if __name__ == "__main__":
    archive_types()
