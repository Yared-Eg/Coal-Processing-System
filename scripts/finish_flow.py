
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

def finish_lab_00054(env):
    # 1. Target the Analysis
    analysis = env['coal.lab.analysis'].search([('name', '=', 'LAB/00054')], limit=1)
    if not analysis:
        print("Error: LAB/00054 not found.")
        return

    print(f"Processing {analysis.name}...")

    # 2. Identify the MO and Product
    mo = analysis.sample_id.mo_id or analysis.lot_id.x_production_id
    product = analysis.product_id
    lot = analysis.lot_id

    if not mo or not product or not lot:
        print("Error: Missing MO, Product, or Lot association.")
        return

    # 3. Create FGR Picking
    picking_type = env.ref('coal_operations_community.picking_type_finished_goods_receipt')
    
    # Destination Clean Coal - Grade B (Fine) - ID 196
    dest_loc = env['stock.location'].browse(196)
    src_loc = mo.production_location_id or env.ref('stock.stock_location_locations_production')

    picking_vals = {
        'picking_type_id': picking_type.id,
        'location_id': src_loc.id,
        'location_dest_id': dest_loc.id,
        'origin': f"QC Approval: {analysis.name}",
        'x_is_production_release': True,
    }
    picking = env['stock.picking'].create([picking_vals])
    print(f"Picking Created: {picking.name}")

    # 4. Create Move
    # In Odoo 19, 'reference' or 'origin' is used. We use 'reference' for the display name of the move.
    move_vals = {
        'product_id': product.id,
        'product_uom_qty': 1.0,
        'product_uom': product.uom_id.id,
        'picking_id': picking.id,
        'location_id': src_loc.id,
        'location_dest_id': dest_loc.id,
        'reference': f"FGR: {lot.name}",
    }
    move = env['stock.move'].create([move_vals])

    # 5. Link existing MO move to prevent double stock
    mo_move = mo.move_finished_ids.filtered(lambda m: m.product_id == product and m.state not in ['done', 'cancel'])
    if mo_move:
        print(f"Linking existing MO Move {mo_move.id} to Picking...")
        mo_move.write({
            'picking_id': picking.id,
            'location_dest_id': dest_loc.id,
            'quantity': 0
        })

    # 6. Create Move Line
    env['stock.move.line'].create([{
        'picking_id': picking.id,
        'move_id': move.id,
        'product_id': product.id,
        'lot_id': lot.id,
        'quantity': 0,
        'location_id': src_loc.id,
        'location_dest_id': dest_loc.id,
        'product_uom_id': product.uom_id.id
    }])

    # 7. Update Analysis and Sample
    analysis.sample_id.write({'picking_id': picking.id})
    analysis.write({'state': 'approved'})
    
    env.cr.commit()
    print(f"Successfully finished flow for LAB/00054. Picking ID: {picking.name}")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    finish_lab_00054(env)
