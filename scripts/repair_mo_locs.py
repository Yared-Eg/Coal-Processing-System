import sys
import os

sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry

def repair_mo_locs():
    odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
    registry = Registry('Coal_pro')
    
    with registry.cursor() as cr:
        env = api.Environment(cr, SUPERUSER_ID, {})
        # Find all open MOs
        mos = env['mrp.production'].search([('state', 'not in', ['done', 'cancel'])])
        print(f"Repairing {len(mos)} MOs...")
        
        for record in mos:
            # 1. Patch MO Header Location
            correct_mo_dest = record._get_coal_output_location(record.product_id)
            if correct_mo_dest and record.location_dest_id.id != correct_mo_dest.id:
                 print(f"MO {record.name}: Header {record.location_dest_id.name} -> {correct_mo_dest.name}")
                 cr.execute("UPDATE mrp_production SET location_dest_id = %s WHERE id = %s", (correct_mo_dest.id, record.id))
            
            # 2. Patch Finished & By-product Moves
            all_outs = record.move_finished_ids | record.move_byproduct_ids
            for move in all_outs.filtered(lambda m: m.state not in ('done', 'cancel')):
                target_loc = record._get_coal_output_location(move.product_id)
                if target_loc and move.location_dest_id.id != target_loc.id:
                    print(f"MO {record.name} Move {move.id} ({move.product_id.default_code}): {move.location_dest_id.name} -> {target_loc.name}")
                    cr.execute("UPDATE stock_move SET location_dest_id = %s WHERE id = %s", (target_loc.id, move.id))
                    for ml in move.move_line_ids:
                         cr.execute("UPDATE stock_move_line SET location_dest_id = %s WHERE id = %s", (target_loc.id, ml.id))

if __name__ == "__main__":
    repair_mo_locs()
