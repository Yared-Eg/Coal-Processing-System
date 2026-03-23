
import sys
sys.path.append(r'C:\Program Files\Odoo 19.0.20260201\server')
import odoo
from odoo import api, SUPERUSER_ID
from odoo.modules.registry import Registry
from datetime import datetime, timedelta

odoo.tools.config.parse_config(['-c', r'C:\Program Files\Odoo 19.0.20260201\server\odoo.conf'])
registry = Registry('Coal_pro')
with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    
    # Search for ALL moves created today for GRADE-B products
    today = datetime.now().strftime('%Y-%m-%d')
    print(f"Searching for all moves on {today} for Grade B products")
    
    moves = env['stock.move'].search([
        ('create_date', '>=', today),
        ('product_id.name', 'ilike', 'Grade B'),
        ('state', '=', 'done')
    ])
    
    for m in moves:
        print(f"ID: {m.id} | Product: {m.product_id.display_name} | Qty: {m.quantity} | Origin: {m.origin} | To: {m.location_dest_id.complete_name}")

    print("\nCheck if there are moves with QTY 1.0 in FG Quarantine:")
    fg_q_loc = env['stock.location'].search([('name', 'ilike', 'FG Quarantine')], limit=1)
    if fg_q_loc:
        moves_q = env['stock.move'].search([
            ('location_dest_id', 'child_of', fg_q_loc.id),
            ('quantity', '=', 1.0),
            ('state', '=', 'done')
        ])
        for m in moves_q:
             print(f"ID: {m.id} | Product: {m.product_id.display_name} | Qty: {m.quantity} | Origin: {m.origin} | To: {m.location_dest_id.complete_name}")

