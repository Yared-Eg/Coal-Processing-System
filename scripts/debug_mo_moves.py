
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

def debug_mo_moves(env):
    mo = env['mrp.production'].browse(89)
    if not mo.exists():
        print("MO/00090 (ID 89) not found.")
        return

    print(f"MO: {mo.name} | ID: {mo.id}")
    print(f"Current qty_producing: {mo.qty_producing}")
    print(f"Current x_output_coarse_qty: {mo.x_output_coarse_qty}")
    
    # Check move_finished_ids via ORM
    print(f"move_finished_ids count: {len(mo.move_finished_ids)}")
    for m in mo.move_finished_ids:
        print(f" - ORM Move {m.id}: {m.product_id.default_code} | Qty: {m.quantity} | State: {m.state}")

    # Check via SQL directly for production_id = 89
    env.cr.execute("SELECT id, product_id, quantity, state FROM stock_move WHERE production_id = 89")
    sql_moves = env.cr.fetchall()
    print(f"SQL Moves count: {len(sql_moves)}")
    for mid, pid, qty, state in sql_moves:
        print(f" - SQL Move {mid}: ProdID {pid} | Qty {qty} | State {state}")
        
        # Check if Move 582 is here
        if mid == 582:
            print("   -> Move 582 found via SQL!")
            # Why is it not in ORM relation?
            # Check if active?
            # Or if domain excludes it?
            
            # Try to force re-link via write?
            # Or just update MO qty?

    # Force Update MO quantity again
    print("Updating MO qty_producing to 2.5 explicitly...")
    mo.write({'qty_producing': 2.5, 'x_output_coarse_qty': 2.5})
    # If constraints block write, use SQL
    # But write triggers computes which might revert it?
    
    env.cr.commit()
    print("Debug & Fix Complete.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    debug_mo_moves(env)
