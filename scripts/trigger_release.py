
import sys
odoo_path = r'c:\Program Files\Odoo 19.0.20260201\server'
sys.path.append(odoo_path)

import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

config_file = r'c:\Program Files\Odoo 19.0.20260201\server\odoo.conf'
odoo.tools.config.parse_config(['-c', config_file])

db_name = 'Coal_pro'
registry = Registry(db_name)

def trigger_release(env):
    analysis = env['coal.lab.analysis'].search([('name', '=', 'LAB/00054')], limit=1)
    if analysis:
        # Force category to production so it triggers (if needed)
        if not analysis.analysis_category:
            analysis._compute_analysis_category()
            
        print(f"Triggering auto-release for {analysis.name} (Category: {analysis.analysis_category})")
        analysis._action_auto_release_stock()
        env.cr.commit()
        if analysis.picking_id:
            print(f"SUCCESS: Created Picking {analysis.picking_id.name}")
        else:
            print("FAILED: No Picking created (check quality passes/category)")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    trigger_release(env)
