
import sys
import os

# Standard Odoo boilerplate for scripts
os.chdir(r"C:\Program Files\Odoo 19.0.20260201\server")
sys.path.insert(0, os.getcwd())
import odoo
import odoo.tools
import odoo.api
from odoo.modules.registry import Registry
odoo.tools.config.parse_config(['-c', 'odoo.conf'])
registry = Registry('Coal_pro')

def debug_mo_346(env):
    mo_name = 'WH/MO/00346'
    mo = env['mrp.production'].search([('name', '=', mo_name)], limit=1)
    if not mo:
        print(f"MO {mo_name} not found")
        return

    print(f"MO: {mo.name} (ID: {mo.id}) State: {mo.state}")
    print(f"Main Product: {mo.product_id.display_name} (Code: {mo.product_id.default_code})")
    print(f"Qty Producing: {mo.qty_producing}")
    
    print("\nFinished Moves:")
    for move in mo.move_finished_ids:
        print(f"- ID: {move.id} Product: {move.product_id.display_name} (Code: {move.product_id.default_code}) Qty: {move.quantity} State: {move.state} Dest: {move.location_dest_id.name}")
        for ml in move.move_line_ids:
             print(f"  - ML ID: {ml.id} Qty: {ml.quantity} State: {ml.state} Lot: {ml.lot_id.name} Dest: {ml.location_dest_id.name}")

    print("\nByproduct Moves:")
    if hasattr(mo, 'move_byproduct_ids'):
        for move in mo.move_byproduct_ids:
            print(f"- ID: {move.id} Product: {move.product_id.display_name} (Code: {move.product_id.default_code}) Qty: {move.quantity} State: {move.state} Dest: {move.location_dest_id.name}")
            for ml in move.move_line_ids:
                 print(f"  - ML ID: {ml.id} Qty: {ml.quantity} State: {ml.state} Lot: {ml.lot_id.name} Dest: {ml.location_dest_id.name}")

    print("\nWeighbridge Data:")
    wbs = env['coal.weighbridge'].search([('production_id', '=', mo.id)])
    for wb in wbs:
        print(f"- WB: {wb.name} State: {wb.state}")
        for line in wb.line_ids:
            print(f"  - Product: {line.product_id.display_name} Net: {line.net_weight}")

    print("\nALL Related Moves (Direct SQL):")
    env.cr.execute("SELECT id, product_id, state, quantity, product_uom_qty, location_dest_id, raw_material_production_id FROM stock_move WHERE production_id = %s OR raw_material_production_id = %s", (mo.id, mo.id))
    for row in env.cr.dictfetchall():
        p = env['product.product'].browse(row['product_id'])
        loc = env['stock.location'].browse(row['location_dest_id'])
        type_str = "Finished" if not row['raw_material_production_id'] else "Raw"
        print(f"- ID: {row['id']} ({type_str}) Product: {p.display_name} (Code: {p.default_code}) Qty: {row['quantity']} State: {row['state']} Dest: {loc.name}")

    # Check _find_related_output_product logic
    coarse_prod = mo._find_related_output_product(mo, 'COARSE')
    print(f"\n_find_related_output_product(COARSE): {coarse_prod.display_name if coarse_prod else 'None'}")
    
    fine_prod = mo._find_related_output_product(mo, 'FINE')
    print(f"_find_related_output_product(FINE): {fine_prod.display_name if fine_prod else 'None'}")

if __name__ == '__main__':
    with registry.cursor() as cr:
        env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
        debug_mo_346(env)
