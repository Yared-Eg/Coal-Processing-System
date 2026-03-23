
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
    
    # 1. Inspect Finished Moves and their Pickings
    print("Checking Finished Moves:")
    for m in mo.move_finished_ids:
        p_name = m.picking_id.name if m.picking_id else "None"
        p_id = m.picking_id.id if m.picking_id else "None"
        print(f"  Move: {m.id} | Product: {m.product_id.display_name} | Picking: {p_name} (ID: {p_id})")
        
    # 2. Check for ANY Lab Analysis linked to ANY Picking in the system (Deep Search)
    print("\nSearching for all Lab Analyses with fgr_id populated...")
    cr.execute("SELECT id, name, fgr_id FROM coal_lab_analysis WHERE fgr_id IS NOT NULL")
    rows = cr.fetchall()
    for row in rows:
        ana_id, ana_name, fgr_id = row
        picking = env['stock.picking'].browse(fgr_id)
        if picking.exists():
            print(f"  Analysis {ana_name} (ID: {ana_id}) -> Picking {picking.name} (ID: {fgr_id}) | Origin: {picking.origin}")
            
            # If the picking is linked to our MO or is one of the generic duplicates
            if mo_name in (picking.origin or '') or picking.production_id.id == mo.id:
                print(f"    HIT: Unlinking Analysis {ana_id} from Picking {fgr_id}")
                cr.execute("UPDATE coal_lab_analysis SET fgr_id = NULL WHERE id = %s", (ana_id,))
            else:
                print(f"    (Not related to MO/175)")
        else:
             print(f"  Analysis {ana_name} (ID: {ana_id}) -> Picking ID {fgr_id} (DOES NOT EXIST)")
             cr.execute("UPDATE coal_lab_analysis SET fgr_id = NULL WHERE id = %s", (ana_id,))
             print(f"    FIXED: Cleared dead reference.")

    cr.commit()
    print("\nUnlink process completed.")
