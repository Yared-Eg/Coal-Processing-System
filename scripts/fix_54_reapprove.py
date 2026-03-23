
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

def fix_analysis_54_properly(env):
    analysis = env['coal.lab.analysis'].search([('name', '=', 'LAB/00054')], limit=1)
    if not analysis:
        print("Analysis LAB/00054 not found")
        return
        
    print(f"Found Analysis: {analysis.id} in state {analysis.state}")
    
    # 1. Reset to submitted to allow re-approval
    analysis.write({'state': 'submitted'})
    
    # 2. Call the newly updated action_approve()
    # This should trigger _action_auto_release_stock() automatically
    print("Calling action_approve()...")
    action = analysis.action_approve()
    
    env.cr.commit()
    
    if analysis.picking_id:
        print(f"SUCCESS: Created Picking {analysis.picking_id.name}")
        print(f"Redirect Action: {action}")
    else:
        print("FAILED: No Picking created. Check logs or is_moisture_pass/is_gcv_pass logic.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    fix_analysis_54_properly(env)
