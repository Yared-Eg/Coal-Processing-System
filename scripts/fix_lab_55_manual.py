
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

def fix_lab_55_manual(env):
    rec = env['coal.lab.analysis'].search([('name', '=', 'LAB/00055')], limit=1)
    if not rec:
        print("LAB/00055 not found")
        return

    print(f"Processing {rec.name}...")
    
    # Locations (Verified by previous debug)
    # Production (12) -> Clean Coal Grade B Coarse (195)
    quarantine_loc = env['stock.location'].browse(12)
    stock_loc = env['stock.location'].browse(195)
    
    # Picking Type
    picking_type = env.ref('coal_operations_community.picking_type_finished_goods_receipt')
    
    # Create Picking
    print("Creating Picking...")
    picking_vals = {
        'picking_type_id': picking_type.id,
        'location_id': quarantine_loc.id,
        'location_dest_id': stock_loc.id,
        'origin': f"QC Approval: {rec.name}",
        'x_is_production_release': True,
    }
    picking = env['stock.picking'].create(picking_vals)
    print(f"Picking Created: {picking.name}")
    
    # Create Move (Using correct field 'description_picking' and NO 'lot_ids')
    print("Creating Stock Move...")
    move_vals = {
        'description_picking': f"FGR: {rec.lot_id.name}",
        'product_id': rec.product_id.id,
        'product_uom_qty': 1,
        'product_uom': rec.product_id.uom_id.id,
        'picking_id': picking.id,
        'location_id': quarantine_loc.id,
        'location_dest_id': stock_loc.id,
    }
    move = env['stock.move'].create(move_vals)
    print(f"Move Created: {move.id}")
    
    # Confirm Picking
    picking.action_confirm()

    # Link Sample
    if rec.sample_id:
        rec.sample_id.write({'picking_id': picking.id})

    # Create Move Line (Self-Healing)
    print("Creating Move Line...")
    env['stock.move.line'].create({
         'picking_id': picking.id,
         'move_id': move.id,
         'product_id': move.product_id.id,
         'lot_id': rec.lot_id.id,
         'quantity': 0,
         'location_id': move.location_id.id,
         'location_dest_id': move.location_dest_id.id,
         'product_uom_id': move.product_uom.id
     })

    rec.message_post(body=f"🚛 <b>Production Ticket Created:</b> {picking.name}. Waiting for Weighbridge Net Weight.")
    env.cr.commit()
    print("SUCCESS: Fix Complete.")

with registry.cursor() as cr:
    env = api.Environment(cr, SUPERUSER_ID, {})
    fix_lab_55_manual(env)
