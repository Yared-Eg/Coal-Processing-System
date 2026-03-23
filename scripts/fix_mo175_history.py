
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
    loc_reject_stock = env['stock.location'].search([('name', 'ilike', 'Primary Reject Stock')], limit=1)
    loc_disposal = env['stock.location'].search([('name', 'ilike', 'Disposal Area')], limit=1)
    loc_b_coarse_q = env['stock.location'].search([('name', 'ilike', 'QC – Grade B Coarse')], limit=1)
    loc_b_fine_q = env['stock.location'].search([('name', 'ilike', 'QC – Grade B Fine')], limit=1)
    loc_reject_q = env['stock.location'].search([('name', 'ilike', 'QC – Reject')], limit=1)

    print(f"Found locations: RejectStock={loc_reject_stock.id}, Disposal={loc_disposal.id}, BCoarseQ={loc_b_coarse_q.id}")

    # Fix MO Header
    if loc_reject_stock:
        mo.location_src_id = loc_reject_stock.id
    if loc_b_coarse_q:
        mo.location_dest_id = loc_b_coarse_q.id

    # Fix Raw Moves (Components)
    for m in mo.move_raw_ids:
        if m.product_id.default_code == 'REJECT-WIP' and loc_reject_stock:
            m.location_id = loc_reject_stock.id
            # Also fix move lines
            for ml in m.move_line_ids:
                ml.location_id = loc_reject_stock.id
            print(f"Fixed component REJECT-WIP location to {loc_reject_stock.complete_name}")

    # Fix Finished Moves (Outputs)
    for m in mo.move_finished_ids:
        p_code = (m.product_id.default_code or '').upper()
        p_name = (m.product_id.name or '').upper()
        
        target_loc = False
        if 'GRADE-B-COARSE' in p_code:
            target_loc = loc_b_coarse_q
        elif 'GRADE-B-FINE' in p_code:
            target_loc = loc_b_fine_q
        elif 'REJECT-WIP' in p_code:
            target_loc = loc_reject_q
        elif 'DISPOSE' in p_name:
            target_loc = loc_disposal
            
        if target_loc:
            m.location_dest_id = target_loc.id
            for ml in m.move_line_ids:
                ml.location_dest_id = target_loc.id
            print(f"Fixed output {m.product_id.name} destination to {target_loc.complete_name}")

    cr.commit()
    print(f"\nMove history for {mo_name} successfully corrected.")
