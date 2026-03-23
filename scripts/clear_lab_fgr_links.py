
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # 1. Find Lab Analyses linked to MO/175
    mo_name = 'WH/MO/00175'
    analyses = env['coal.lab.analysis'].search([('sample_id.mo_id.name', '=', mo_name)])
    
    for ana in analyses:
        if ana.fgr_id:
            print(f"Clearing fgr_id reference on Lab {ana.name} (Linked to picking {ana.fgr_id.name})")
            # Clear reference so picking can be deleted
            cr.execute("UPDATE coal_lab_analysis SET fgr_id = NULL WHERE id = %s", (ana.id,))

    cr.commit()
    print("References cleared. You should now be able to delete the pickings from the UI.")
