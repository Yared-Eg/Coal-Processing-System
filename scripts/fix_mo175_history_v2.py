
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
    if not mo:
        print(f"MO {mo_name} not found!")
        sys.exit()

    # Find required locations
    loc_reject_stock = env.ref('coal_operations_community.location_primary_reject_stock', raise_if_not_found=False)
    if not loc_reject_stock:
        loc_reject_stock = env['stock.location'].search([('name', 'ilike', 'Primary Reject Stock')], limit=1)

    print(f"Using Reject Stock Location: {loc_reject_stock.id if loc_reject_stock else 'None'} | {loc_reject_stock.complete_name if loc_reject_stock else 'None'}")

    # Fix MO Header
    if loc_reject_stock:
        mo.location_src_id = loc_reject_stock.id

    # Fix Raw Moves (Components)
    for m in mo.move_raw_ids:
        if m.product_id.default_code == 'REJECT-WIP' and loc_reject_stock:
            m.location_id = loc_reject_stock.id
            # Also fix move lines
            for ml in m.move_line_ids:
                ml.location_id = loc_reject_stock.id
            print(f"Corrected REJECT-WIP component source to {loc_reject_stock.complete_name}")

    cr.commit()
    print(f"\nMove history for {mo_name} Reject Inventory successfully corrected.")
