
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    mo_name = 'WH/MO/00175'
    mo = env['mrp.production'].search([('name', '=', mo_name)], limit=1)
    print(f"MO: {mo_name} (ID: {mo.id})")
    
    # 1. Any picking with origin containing MO name
    pickings = env['stock.picking'].search(['|', ('origin', 'ilike', '%' + mo_name + '%'), ('production_id', '=', mo.id)])
    for p in pickings:
        print(f"  Picking: {p.name} (ID: {p.id}) | Origin: {p.origin} | Production ID: {getattr(p, 'production_id', 'N/A')}")
        
    # 2. Check for ANY Lab Analysis linked to THESE pickings
    if pickings:
        p_ids = pickings.ids
        analyses = env['coal.lab.analysis'].search([('fgr_id', 'in', p_ids)])
        for ana in analyses:
            print(f"    Linked Analysis: {ana.name} (ID: {ana.id}) points to Picking {ana.fgr_id.id}")
            # FORCE CLEAR
            cr.execute("UPDATE coal_lab_analysis SET fgr_id = NULL WHERE id = %s", (ana.id,))
            print(f"    UNLINKED Analysis {ana.id} via SQL.")

    cr.commit()
    print("Cleanup attempt finished.")
