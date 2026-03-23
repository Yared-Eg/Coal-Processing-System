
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
    print(f"--- Deleting Problematic MOs (Final Attempt): {mo_names} ---")
    
    for name in mo_names:
        mo = env['mrp.production'].search([('name', '=', name)], limit=1)
        if mo:
            mo_id = mo.id
            print(f"Processing MO: {name} (ID: {mo_id})")
            
            # 1. Custom Coal App Tables
            cr.execute("DELETE FROM coal_finished_receipt WHERE production_id = %s", (mo_id,))
            cr.execute("DELETE FROM coal_sample WHERE mo_id = %s", (mo_id,))
            
            # 2. Odoo Standard Tables
            # Workorders
            cr.execute("DELETE FROM mrp_workorder WHERE production_id = %s", (mo_id,))
            
            # Moves & Lines - use direct SQL deletion for efficiency and safety
            # We must delete lines first
            query_lines = """
                DELETE FROM stock_move_line 
                WHERE move_id IN (SELECT id FROM stock_move WHERE production_id = %s OR raw_material_production_id = %s)
            """
            cr.execute(query_lines, (mo_id, mo_id))
            
            query_moves = "DELETE FROM stock_move WHERE production_id = %s OR raw_material_production_id = %s"
            cr.execute(query_moves, (mo_id, mo_id))
            
            # 3. Traceability
            cr.execute("UPDATE stock_lot SET x_production_id = NULL WHERE x_production_id = %s", (mo_id,))
            
            # 4. Final MO Deletion
            cr.execute("DELETE FROM mrp_production WHERE id = %s", (mo_id,))
            print(f"Successfully removed {name}")
        else:
            print(f"MO {name} not found, skipping.")
            
    cr.commit()
    print("\nCleanup Complete. The violations have been purged.")
