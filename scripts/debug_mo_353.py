import sys
import os

os.chdir(r"C:\Program Files\Odoo 19.0.20260201\server")
sys.path.insert(0, os.getcwd())

import odoo
from odoo.modules.registry import Registry

odoo.tools.config.parse_config(['-c', 'odoo.conf'])
registry = Registry('Coal_pro')

with registry.cursor() as cr:
    env = odoo.api.Environment(cr, odoo.SUPERUSER_ID, {})
    
    mo = env['mrp.production'].search([('name', '=', 'WH/MO/00353')], limit=1)
    if not mo:
        print('MO not found')
    else:
        print(f'MO: {mo.name} State: {mo.state}')
        print('--- MO Moves ---')
        for m in mo.move_finished_ids:
            print(f'Move: {m.id} Product: {m.product_id.default_code} Qty: {m.quantity} State: {m.state} Locs: {m.location_id.complete_name} -> {m.location_dest_id.complete_name}')
            for ml in m.move_line_ids:
                lot_name = ml.lot_id.name if ml.lot_id else None
                print(f'  MLine: {ml.id} qty: {ml.quantity} state: {ml.state} locs: {ml.location_id.complete_name} -> {ml.location_dest_id.complete_name} lot: {lot_name}')
                
                if ml.lot_id and ml.state == 'done':
                    all_quants = env['stock.quant'].search([('lot_id', '=', ml.lot_id.id)])
                    for aq in all_quants:
                        print(f'    Quant for lot: id={aq.id} qty={aq.quantity} loc={aq.location_id.complete_name}')
        
        # Manually check the quant via SQL
        print('--- Raw SQL Quant Check ---')
        env.cr.execute('''
            SELECT sq.id, sq.quantity, sl.complete_name, pt.name, p.default_code, sq.lot_id
            FROM stock_quant sq
            JOIN stock_location sl ON sq.location_id = sl.id
            JOIN product_product p ON sq.product_id = p.id
            JOIN product_template pt ON p.product_tmpl_id = pt.id
            WHERE sq.lot_id IN (
                SELECT lot_id FROM stock_move_line WHERE move_id IN %s AND lot_id IS NOT NULL
            )
        ''', (tuple(mo.move_finished_ids.ids),))
        
        for q in env.cr.dictfetchall():
            print(f"SQL Quant: ID={q['id']} Qty={q['quantity']} Loc={q['complete_name']} Product={q['default_code']}")
