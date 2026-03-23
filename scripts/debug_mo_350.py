import sys, os
os.chdir(r"C:\Program Files\Odoo 19.0.20260201\server")
sys.path.insert(0, os.getcwd())
import odoo, odoo.tools, odoo.api
from odoo.modules.registry import Registry
odoo.tools.config.parse_config(['-c', 'odoo.conf'])
registry = Registry('Coal_pro')

with registry.cursor() as cr:
    env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00350')], limit=1)
    if not mo:
        print("MO not found")
    else:
        print(f"MO: {mo.name} (ID: {mo.id}) State: {mo.state}")
        print(f"Main Product: {mo.product_id.default_code} qty_producing: {mo.qty_producing}")
        
        print("\nALL Moves (SQL):")
        env.cr.execute("""
            SELECT sm.id, pp.default_code, sm.state, sm.quantity, sm.product_uom_qty, 
                   sl.complete_name as dest, sm.raw_material_production_id
            FROM stock_move sm
            JOIN product_product pp ON sm.product_id = pp.id
            JOIN stock_location sl ON sm.location_dest_id = sl.id
            WHERE sm.production_id = %s OR sm.raw_material_production_id = %s
            ORDER BY sm.raw_material_production_id NULLS FIRST, sm.id
        """, (mo.id, mo.id))
        for r in env.cr.dictfetchall():
            t = "Raw" if r['raw_material_production_id'] else "Out"
            print(f"  [{t}] ID:{r['id']} {r['default_code']} qty={r['quantity']} state={r['state']} dest={r['dest']}")
        
        print("\nWeighbridge:")
        wbs = env['coal.weighbridge'].search([('production_id', '=', mo.id)])
        for wb in wbs:
            print(f"  WB: {wb.name} State: {wb.state}")
            for line in wb.line_ids:
                print(f"    Product: {line.product_id.default_code} Net: {line.net_weight}")
        
        wb_vals = mo._get_weighbridge_net_values(mo)
        print(f"\n_get_weighbridge_net_values: {wb_vals}")
