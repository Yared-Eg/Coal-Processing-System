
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
    print(f"--- Deleting Problematic MOs: {mo_names} ---")
    
    for name in mo_names:
        mo = env['mrp.production'].search([('name', '=', name)], limit=1)
        if mo:
            print(f"Deleting MO: {mo.name} (ID: {mo.id})")
            
            # Delete finished moves and lines
            for move in mo.move_finished_ids:
                cr.execute("DELETE FROM stock_move_line WHERE move_id = %s", (move.id,))
                cr.execute("DELETE FROM stock_move WHERE id = %s", (move.id,))
            
            # Delete raw moves and lines
            for move in mo.move_raw_ids:
                cr.execute("DELETE FROM stock_move_line WHERE move_id = %s", (move.id,))
                cr.execute("DELETE FROM stock_move WHERE id = %s", (move.id,))
            
            # Delete the MO
            cr.execute("DELETE FROM mrp_production WHERE id = %s", (mo.id,))
            print(f"Successfully removed {name}")
        else:
            print(f"MO {name} not found, skipping.")
            
    cr.commit()
    print("Cleanup Complete. You can now upgrade the module safely.")
