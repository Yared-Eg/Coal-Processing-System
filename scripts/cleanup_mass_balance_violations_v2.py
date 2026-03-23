
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    mo_names = ['WH/MO/00126', 'WH/MO/00129']
    print(f"--- Deleting Problematic MOs and Related Records: {mo_names} ---")
    
    for name in mo_names:
        mo = env['mrp.production'].search([('name', '=', name)], limit=1)
        if mo:
            mo_id = mo.id
            print(f"Processing MO: {mo.name} (ID: {mo_id})")
            
            # 1. Delete Finished Goods Receipts (FGR)
            # Find related pickings first if any
            # Note: The error said 'coal_finished_receipt' specifically.
            cr.execute("DELETE FROM coal_finished_receipt WHERE production_id = %s", (mo_id,))
            
            # 2. Delete Samples
            cr.execute("DELETE FROM coal_sample WHERE mo_id = %s", (mo_id,))
            
            # 3. Delete Stock Move Lines & Moves
            # Raw moves
            for move in mo.move_raw_ids:
                cr.execute("DELETE FROM stock_move_line WHERE move_id = %s", (move.id,))
                cr.execute("DELETE FROM stock_move WHERE id = %s", (move.id,))
            
            # Finished moves
            for move in mo.move_finished_ids:
                cr.execute("DELETE FROM stock_move_line WHERE move_id = %s", (move.id,))
                cr.execute("DELETE FROM stock_move WHERE id = %s", (move.id,))
            
            # 4. Detach Lots (or delete if only used here)
            # Find lots created by this MO
            cr.execute("UPDATE stock_lot SET x_production_id = NULL WHERE x_production_id = %s", (mo_id,))
            
            # 5. Delete the MO
            cr.execute("DELETE FROM mrp_production WHERE id = %s", (mo_id,))
            print(f"Successfully removed {name} and its trace data.")
        else:
            print(f"MO {name} not found, skipping.")
            
    cr.commit()
    print("\nCleanup Complete. The database is now ready for the Mass Balance Guard.")
