import sys, os
os.chdir(r"C:\Program Files\Odoo 19.0.20260201\server")
sys.path.insert(0, os.getcwd())
import odoo
from odoo.modules.registry import Registry
odoo.tools.config.parse_config(['-c', 'odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    
    lot_name = 'WH/IN/00072-20260317'
    lot = env['stock.lot'].search([('name', '=', lot_name)], limit=1)
    if lot:
        print(f"Lot Found: {lot.id} - {lot.name}")
        
        # Look for any analysis that might be for this lot, even if not linked
        cr.execute("SELECT id, name, lot_id, state, result FROM coal_lab_analysis ORDER BY id DESC LIMIT 10")
        analyses = cr.dictfetchall()
        print(f"Recent Analyses in DB:")
        for a in analyses:
            print(f"  {a}")
            
        # Is there any analysis we can link?
        # Let's see if the user created one recently that has lot_id = NULL
        cr.execute("SELECT id, name, state FROM coal_lab_analysis WHERE lot_id IS NULL ORDER BY id DESC LIMIT 5")
        null_analyses = cr.dictfetchall()
        print(f"Analyses with NULL lot_id: {null_analyses}")
        
        picking = env['stock.picking'].search([('name', '=', 'WH/IN/00072')])
        if picking:
            print(f"Picking Found: {picking.id}")
            cr.execute("SELECT id, name FROM coal_sample WHERE picking_id = %s", (picking.id,))
            samples = cr.dictfetchall()
            print(f"Samples for Picking: {samples}")
            for s in samples:
                cr.execute("SELECT id, name, state, result, lot_id FROM coal_lab_analysis WHERE sample_id = %s", (s['id'],))
                print(f"  Analyses for Sample {s['id']}: {cr.dictfetchall()}")
                
